"""All pipeline I/O for this standalone original-pipeline rerun goes through S3 -- there is
no local inputs/outputs store for generated data. Static reference inputs checked into the
repo (inputs/weather_stations.csv, variantsID_mapping_20240624.csv, etc.) are read locally as
before; only retrieved/derived data goes through here.

Paths passed to these helpers are the same relative path strings the notebooks already build
(e.g. "outputs/daily/foo.csv", "inputs/{station_name}.nc"); they're mapped to
s3://S3_BUCKET/S3_PREFIX/<path> and read/written there directly. This prefix
(orig_pipeline_rerun/) is separate from both localized_wrf_data/data_20240624/ (real 2024
production) and test_files/ (the rearchitected sandbox pipeline, whose own s3_io.py this is
copied from) -- it's the original notebooks' own code, actually re-run.

netCDF is the one exception that needs a real file on disk (the underlying netCDF4 C library
has no in-memory write/read path): `to_netcdf`/`read_netcdf` use a throwaway tempfile that is
deleted immediately after the S3 upload/download completes, so nothing persists in the repo's
inputs/outputs trees either way.
"""
import os
import pickle
import tempfile

import boto3
import pandas as pd
import xarray as xr
from botocore.exceptions import ClientError

S3_BUCKET = "climate-energy-forecast"
S3_PREFIX = "orig_pipeline_rerun"

_client = None


def _client_lazy():
    global _client
    if _client is None:
        _client = boto3.client("s3")
    return _client


def s3_uri(path):
    return f"s3://{S3_BUCKET}/{S3_PREFIX}/{path}"


def s3_key(path):
    return f"{S3_PREFIX}/{path}"


# --- Overwrite protection (the bucket has no versioning, so a replaced file is gone for good) ---

# To replace files on purpose, run this in the notebook first:  import s3_io; s3_io.OVERWRITE = True
OVERWRITE = False
_written = set()   # files saved by this session, which it may save again


def exists(path):
    try:
        _client_lazy().head_object(Bucket=S3_BUCKET, Key=s3_key(path))
        return True
    except ClientError as error:
        if error.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
            return False
        raise


def check_new(*paths):
    """Stop if any of these files are already in S3. Call it before a slow step."""
    if OVERWRITE:
        return
    found = [s3_uri(path) for path in paths if path not in _written and exists(path)]
    if found:
        raise FileExistsError(
            "These files are already in S3, so nothing was saved:\n  " + "\n  ".join(found)
            + "\nMove or rename them first. To replace them on purpose, run: import s3_io; s3_io.OVERWRITE = True")


# --- CSV ---

def read_csv(path, **kwargs):
    return pd.read_csv(s3_uri(path), **kwargs)


def to_csv(df, path, **kwargs):
    check_new(path)
    df.to_csv(s3_uri(path), **kwargs)
    _written.add(path)


# --- pickle ---

def read_pickle(path):
    body = _client_lazy().get_object(Bucket=S3_BUCKET, Key=s3_key(path))["Body"].read()
    return pickle.loads(body)


def to_pickle(obj, path):
    check_new(path)
    _client_lazy().put_object(Bucket=S3_BUCKET, Key=s3_key(path), Body=pickle.dumps(obj))
    _written.add(path)


# --- netCDF (needs a real file handle; tempfile is deleted right after upload/download) ---

def read_netcdf(path):
    fd, tmp_path = tempfile.mkstemp(suffix=".nc")
    os.close(fd)
    try:
        _client_lazy().download_file(S3_BUCKET, s3_key(path), tmp_path)
        return xr.load_dataset(tmp_path)  # loads fully into memory, so the file can be removed
    finally:
        os.remove(tmp_path)


def to_netcdf(ds, path):
    check_new(path)
    fd, tmp_path = tempfile.mkstemp(suffix=".nc")
    os.close(fd)
    try:
        ds.to_netcdf(tmp_path)
        _client_lazy().upload_file(tmp_path, S3_BUCKET, s3_key(path))
        _written.add(path)
    finally:
        os.remove(tmp_path)

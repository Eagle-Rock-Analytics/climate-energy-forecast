"""All pipeline I/O goes through S3 -- there is no local inputs/outputs store.

Paths passed to these helpers are the same relative path strings the notebooks already
build (e.g. "outputs/daily/foo.csv", "inputs/{station}_temp_(new_core).nc"); they're
mapped to s3://S3_BUCKET/S3_PREFIX/<path> and read/written there directly.

netCDF is the one exception that needs a real file on disk (the underlying netCDF4 C
library has no in-memory write/read path): `to_netcdf`/`read_netcdf` use a throwaway
tempfile that is deleted immediately after the S3 upload/download completes, so nothing
persists in the repo's `inputs/`/`outputs/` trees either way.
"""
import os
import pickle
import shutil
import tempfile

import boto3
import pandas as pd
import xarray as xr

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


# --- CSV ---

def read_csv(path, **kwargs):
    return pd.read_csv(s3_uri(path), **kwargs)


def to_csv(df, path, **kwargs):
    df.to_csv(s3_uri(path), **kwargs)


# --- pickle ---

def read_pickle(path):
    body = _client_lazy().get_object(Bucket=S3_BUCKET, Key=s3_key(path))["Body"].read()
    return pickle.loads(body)


def to_pickle(obj, path):
    _client_lazy().put_object(Bucket=S3_BUCKET, Key=s3_key(path), Body=pickle.dumps(obj))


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
    fd, tmp_path = tempfile.mkstemp(suffix=".nc")
    os.close(fd)
    try:
        ds.to_netcdf(tmp_path)
        _client_lazy().upload_file(tmp_path, S3_BUCKET, s3_key(path))
    finally:
        os.remove(tmp_path)


def upload_local_file(local_path, path):
    """Upload a local file to S3 and delete it. Only for cases where an external library
    (climakitae's Export processor) insists on writing to a real path on disk -- nothing
    is meant to persist outside S3 once this returns."""
    _client_lazy().upload_file(local_path, S3_BUCKET, s3_key(path))
    os.remove(local_path)

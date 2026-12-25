# Running the Updated Pipeline Using `new_core`

This document describes the updated (new core) pipeline. For its benefits and how its results compare with DFU's, see [new_core_changes.md](new_core_changes.md).

## 1. Overview

The data follows the following pipeline process:

```
WRF (3 km, hourly) ──> 1. Retrieve and localize ──> 2. Detrend ──> 3. Final data ──> 4. Compare
                                  ^                                                      ^
                          HDP station data                                      DFU data_20240624
```

| Step | Notebook in `updated_nbs/` | What it does | Output |
|---|---|---|---|
| 1. Retrieve and localize | `1_retrieve_and_localize.ipynb` | Downloads hourly temperature and humidity, and bias-adjusts the temperature to the weather station | Localized temperature and raw relative humidity |
| 2. Detrend | `2_detrending.ipynb` | Removes the climate trend and builds the 204 weather variants | Hourly library |
| 3. Final data | `3_final_data_manipulation.ipynb` | Turns the hourly library into the files used for demand forecasting | Station files, CDD and HDD, planning-area files and dew point |

The results are then compared with DFU's results in this notebook:

| Notebook in `updated_nbs/` | What it does | Output |
|---|---|---|
| `4_compare_new_core_with_DFU.ipynb` | Compares old core and new core results with DFU's file | Benchmark table and plots |

## 2. Input data

| Input | Source | Used in |
|---|---|---|
| WRF hourly temperature and relative humidity, 3 km, SSP 3-7.0 | Cal-Adapt catalog, through `climakitae` | Step 1 |
| HDP station records | Cal-Adapt catalog, through `climakitae` | Step 1 |
| `CONTROLS` | Repository. Sets the station and which steps to run. | Steps 1-3 |
| `inputs/weather_stations.csv` | Repository | Steps 1-3 |
| `inputs/simulation_list_new_wrf.csv` | Repository. Marks the four simulations to use. | Step 2 |
| `inputs/quantile_bins.csv` | Repository | Step 2 |
| `inputs/variantsID_mapping_20240624.csv` | Repository (DFU's variant list) | Steps 2-3 |
| `inputs/station_weights_04122019.csv` | Repository | Step 3 |

## 3. Settings used

| Setting | Value | Where it is set |
|---|---|---|
| Station | `BAKERSFIELD` | `STATION` in `CONTROLS` |
| Training period | 1981-2010 | `REFERENCE_SLICE` in `1_retrieve_and_localize.ipynb` |
| Localization window | 2,160 hours (90 days) | `window` in `1_retrieve_and_localize.ipynb` |
| Time zone | UTC converted to PST (-8 hours) | `2_detrending.ipynb` and `3_final_data_manipulation.ipynb` |
| Variants | ±25 years around each forecast year, 2022-2050 | `2_detrending.ipynb` |

## 4. What each notebook does

### Step 1: `1_retrieve_and_localize.ipynb`

**Purpose:** Get climate model data and correct the temperatures to the weather station.

| Section | What it does |
|---|---|
| Station list | Reads the station from `CONTROLS` |
| Temperature: fetch | Downloads gridded WRF temperature |
| Temperature: bias-adjust | Localizes to the station's HDP record, trained on 1981-2010. Skipped when `LOCALIZE = 0`. |
| Relative humidity | Downloads humidity at the closest grid cell, with no adjustment |

### Step 2: `2_detrending.ipynb`

**Purpose:** Build the library of 204 weather variants. This is the same method as DFU's original notebook, split out so it can run on its own.

| Section | What it does |
|---|---|
| 1a. Load projections | Reads the localized file and converts the time from UTC to PST |
| 1b. Assign quantile bins | Groups each year's hours into bins, from coldest to hottest |
| 1c. Calculate trends | Fits a 1981-2100 trend to each bin |
| 1d. Create de-trended library | Shifts the surrounding ±25 years to each forecast year's climate |
| Export | Saves the hourly library for the next notebook |

### Step 3: `3_final_data_manipulation.ipynb`

**Purpose:** Turn the hourly library into the files used for demand forecasting.

| Section | What it does |
|---|---|
| 2a-2b. Hourly and daily by station | Hourly temperatures, then daily mean, high, low, CDD and HDD |
| 2c. Annual and monthly CDD/HDD | Adds up degree days by station |
| 2d-2e. Planning areas | Combines stations using weights |
| 3a-3b. Dew point | Calculates dew point by station and planning area |
| Checkpoints | Save each stage, so it can be reloaded without rerunning |

## 5. Comparing with DFU

### `4_compare_new_core_with_DFU.ipynb`

**Purpose:** Show how far `new_core`'s results are from DFU's. Bakersfield and Fresno are compared in the same notebook, and the old core rerun is included as a benchmark for Bakersfield. See [new_core_changes.md](new_core_changes.md) for the changes to the notebooks and the changes that affect the results.

| Section | What it does |
|---|---|
| Settings | Sets the stations and the runs to compare |
| Load the daily files | Reads each run and DFU's file, and stops if any days or variants do not match |
| Benchmarks | Table of temperature, CDD, HDD and yearly peak differences |
| Differences by month | Standard deviation and average of the differences |
| Annual CDD and HDD | Median across variants for each forecast year |


## 6. How to Run the Pipeline

### 6.1 Order

Run the notebooks in this order for each station. Each one reads the files saved by the ones before it.

| Order | Notebook | Approximate time |
|---|---|---|
| 1 | `1_retrieve_and_localize.ipynb` | 40 min for temperature, 2 hours for relative humidity |
| 2 | `2_detrending.ipynb` | 3 min |
| 3 | `3_final_data_manipulation.ipynb`, through section 2c | 4 min |
| 4 | `4_compare_new_core_with_DFU.ipynb` | 2 min |

Set `STATION` in `CONTROLS` before starting. In notebook 4, set `RUNS` to match. The planning-area sections in notebook 3 (2d, 2e and 3b) need every station in the planning area.

`python updated_nbs/run_pipeline.py` runs notebooks 1-3 in full, one after the other.

### 6.2 Environment

- **Notebook 1** needs a development version of `climakitae`, because the training period setting (`reference_slice`) is not in a released version yet. The environment file installs it from the `fix/historical-slice-training-window` branch, fixed to commit `3c9b411dd`. The hub's own `climakitae` (1.6.0) does not have this setting.
- **Notebooks 2-4** do not use `climakitae`. They need `xarray`, `pandas`, `numpy`, `boto3` and `s3fs`, and notebook 4 also needs `matplotlib`. The main versions we used are in section 7.1.
- **To create the environment:** `conda env create -f updated_nbs/environment_new_core.yml`, then `conda activate dfu-new-core`.
- **All notebooks** need AWS access to the `climate-energy-forecast` S3 bucket.

**To set up on JupyterHub**, run these in a terminal from the main project folder:

```
conda env create -f updated_nbs/environment_new_core.yml
conda activate dfu-new-core
python -m ipykernel install --user --name dfu-new-core
```

Then open each notebook and choose the `dfu-new-core` kernel. The notebooks find the project folder themselves, so no paths need to be changed.

### 6.3 Where the outputs go

All paths are under `s3://climate-energy-forecast/orig_pipeline_rerun/`. `{TAG}` is built from `CONTROLS`, for example `_LOCALIZE1_DETREND1_STATIONBAKERSFIELD`.

| Output | Path |
|---|---|
| Localized temperature | `inputs/{station_name}_temp_(new_core).nc` |
| Relative humidity | `inputs/{station_name}_rh_(new_core).nc` |
| Hourly library | `outputs/hourlytemp_detrended_allyears{TAG}.pkl` |
| Daily by station | `outputs/daily/WS_daily_TEMP_detrended_{STATION}_{date}{TAG}.csv` |
| Annual and monthly CDD/HDD | `outputs/annual_CDD65{TAG}.csv` and similar |

The bucket has no versioning, so the notebooks stop with an error if a file is already in S3. Move or rename the existing file before running the same station again. To replace files on purpose, run `import s3_io; s3_io.OVERWRITE = True` in the notebook first.

## 7. Versioning

Below are the versions and settings of the software used to run these notebooks.

### 7.1 Software

| | Version |
|---|---|
| climakitae | 1.7.2 development version (commit `3c9b411dd`) |
| Python | 3.12.7 |
| xsdba | 0.7.0 |
| xarray | 2025.1.1 |
| pandas | 2.2.3 |
| numpy | 2.0.2 |
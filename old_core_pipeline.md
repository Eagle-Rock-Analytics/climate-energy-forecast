# Re-generating DFU Results Using `old_core`

This document describes the original (old core) pipeline that reproduces DFU's 2024 results. For the results, see [the reproduction document](DFU_Reproduction_Documentation_Layout.md).

## 1. Overview

The data follows the following pipeline process:

```
WRF (3 km, hourly) ──> 1. Retrieve ──> 2. Localize ──> 3. Detrend ──> 4. Compare
                                           ^                             ^
                                    HadISD station data          DFU data_20240624
```

| Step | Notebook in `orig_nbs/` | What it does | Output |
|---|---|---|---|
| 1. Retrieve | `Lumen get_hourly_WRF_data_from_climakitae.ipynb` | Downloads raw hourly temperature at the grid cell closest to the station | Raw hourly CSV |
| 2. Localize | `Lumen_localize_reproduce_DFU.ipynb` | Bias-adjusts the raw data to the weather station | Localized hourly CSV |
| 3. Detrend | `Lumen_detrending_fixed.ipynb` | Removes the climate trend and builds the 204 weather variants | Daily temperature, CDD and HDD CSV |


The results are then checked against DFU's in these notebooks:

| Notebook in `orig_nbs/` | What it does | Output |
|---|---|---|
| `compare_with_DFU.ipynb` | Checks the result against DFU's file | Pass/fail table and plots |
| `compare_downstream_metrics.ipynb` | Compares annual and monthly degree days and yearly peaks with DFU | Tables and plots |

## 2. Input data

| Input | Source | Used in |
|---|---|---|
| WRF hourly air temperature, 3 km, SSP 3-7.0 | Cal-Adapt catalog, through `climakitae` | Step 1 |
| HadISD station records | Public `cadcat` S3 bucket | Step 2 |
| `inputs/weather_stations.csv` | Repository | Steps 1-3 |
| `inputs/variantsID_mapping_20240624.csv` | Repository. DFU's variant list, which also sets the four simulations: EC-Earth3 (r1i1p1f1), MIROC6 (r1i1p1f1), MPI-ESM1-2-HR (r3i1p1f1), TaiESM1 (r1i1p1f1) | Steps 1-3 |
| `inputs/quantile_bins.csv` | Repository | Step 3 |

## 3. Settings that reproduce DFU

| Setting | Value | How we know |
|---|---|---|
| Station data | HadISD | Matches DFU |
| Training period | Jan 1, 1980 - Aug 31, 2014 | Starting in Sept 1980, or ending in Dec 2013 or Dec 2014, gave worse matches |
| Method | Quantile delta mapping, 20 quantiles | Matches DFU |
| Window | 90 time steps (90 hours, about ±2 days) | Matches DFU |
| Time zone | UTC converted to PST (-8 hours) | From DFU's original notebook |
| Variants | ±25 years around each forecast year, 2022-2050 | From DFU's original notebook |

## 4. What each notebook does

### Step 1: `Lumen get_hourly_WRF_data_from_climakitae.ipynb`

**Purpose:** Get the raw climate model temperatures for one station, with no adjustment.

It finds the grid cell closest to the station, downloads the data in pieces, checks for missing hours, and saves one file to S3.

### Step 2: `Lumen_localize_reproduce_DFU.ipynb`

**Purpose:** Correct the raw temperatures so they match the weather station's climate. This step has the training period that reproduces DFU.

| Section | What it does |
|---|---|
| Settings and Setup | Sets the station, training period, quantiles, window and output tag |
| Load raw WRF temperatures | Reads the file from step 1 |
| Load the HadISD station record | Reads the observed temperatures and converts them to °F |
| Check the inputs | Prints date ranges and missing hours |
| Localize each simulation | Applies quantile delta mapping to each of the four simulations |
| Quick look | Plots raw, localized and observed temperatures |
| Save | Writes the localized file to S3 |

### Step 3: `Lumen_detrending_fixed.ipynb`

**Purpose:** Build DFU's library of 204 weather variants for each forecast year. This is DFU's own method.

| Section | What it does |
|---|---|
| 1a. Load projections | Reads the file from step 2 and converts the time from UTC to PST |
| 1b. Assign quantile bins | Ranks every hour within its year and groups the hours into bins, from coldest to hottest |
| 1c. Calculate trends | Fits a smooth 1981-2100 trend to each bin |
| 1d. Create de-trended library | For each forecast year from 2022 to 2050, takes the 25 years before and after it and shifts them to that year's climate |
| 2a. Hourly by station | Saves hourly temperatures (off by default, because the file is about 500 MB) |
| 2b. Daily by station | Calculates daily mean, high, low, CDD and HDD. **This is the file we compare with DFU.** |
| 2c. Annual and monthly CDD/HDD | Adds up degree days by station. Not run for this reproduction. |
| 2d-2e. Planning areas | Combines stations using weights. Not run for this reproduction. |
| 3a-3b. Dew point | Calculates dew point from temperature and humidity. Not run for this reproduction. |
| Summary charts | Interactive plots of the detrending. Not run for this reproduction. |

## 5. Comparing with DFU

### `compare_with_DFU.ipynb`

**Purpose:** Decide whether a rerun reproduces DFU's daily file. `compare_with_DFU_Burbank.ipynb` is the same notebook for Burbank, with an extra section comparing the September step at both stations.

| Section | What it does |
|---|---|
| Settings | Sets the station, the run to check and the pass limits |
| Load and match | Pairs both files by date and variant, and stops if any rows are missing |
| Summary | Pass or fail table, and total CDD and HDD |
| Differences from DFU | Standard deviation, average and distribution of the differences |
| One sample year | Plots both versions for one variant and year |
| Largest misses | Lists the days that differ most |

### `compare_downstream_metrics.ipynb`

**Purpose:** Check that the numbers DFU uses for forecasting match, not only the daily temperatures.

| Section | What it does |
|---|---|
| 1. Annual CDD and HDD | Median and range across variants for each forecast year |
| 2. Every threshold | Difference at all eight degree-day thresholds |
| 3. Hottest day of each year | Compares yearly peaks |
| 4. Monthly CDD and HDD | Shows whether the September step matters |

## 6. Re-writes and Data Manipulation

### 6.1 What we changed from DFU's original notebooks

| Change | Why |
|---|---|
| Retrieval and localization are now separate steps | Lets us set the training period ourselves, without an old climakitae environment |
| Retrieval downloads in pieces and can resume | Downloads occur in chunks and are less likely to crash JupyterHub |
| Files are read from and written to S3 | One shared location for the hub and laptops |
| Added a comparison notebook | Gives a repeatable pass/fail check |

### 6.2 What we did not change

Detrending method and final data manipulation is not changed.

## 7. How to Run the Pipeline

### 7.1 Order

Run the notebooks in this order for each station. Notebooks 2 and 3 read the file saved by the one before, and both comparison notebooks read the daily file from notebook 3.

| Order | Notebook | Where we ran it | Approximate time |
|---|---|---|---|
| 1 | `Lumen get_hourly_WRF_data_from_climakitae.ipynb` | JupyterHub | 20 min |
| 2 | `Lumen_localize_reproduce_DFU.ipynb` | Laptop | 2 min |
| 3 | `Lumen_detrending_fixed.ipynb`, through section 2b | Laptop | 5 min |
| 4 | `compare_with_DFU.ipynb` | Laptop | 2 min |
| 5 | `compare_downstream_metrics.ipynb`, once all stations are done | Laptop | |

The station name must be the same in notebooks 1-4, and `TAG` must be the same in notebooks 2 and 3. In notebooks 4 and 5, set `RUN` to the date stamp that notebook 3 prints.

### 7.2 Environment

- **Notebook 1** needs `climakitae`. We used version 1.6.0 on JupyterHub.
- **Notebooks 2-5** do not use `climakitae`. They need `xarray`, `pandas`, `numpy`, `matplotlib`, `boto3` and `s3fs`. Notebook 2 also needs `xsdba`, and notebook 3 also needs `panel`, `hvplot`, `holoviews` and `bokeh`. The main versions we used are in section 8.1.
- **To create the environment:** `conda env create -f environment_old_core.yml`, then `conda activate dfu-old-core`.
- **All notebooks** need AWS access to the `climate-energy-forecast` S3 bucket.

### 7.3 Where the outputs go

All paths are under `s3://climate-energy-forecast/orig_pipeline_rerun/`.

| Output | Path |
|---|---|
| Raw hourly | `outputs/projections/hourlyTEMP_SSP3-7.0_{station_name}_closestgridcell_3km.csv` |
| Localized hourly | `outputs/projections/hourlyTemp_SSP3-7.0_{station_name}_3km_dfu_repro.csv` |
| Daily results | `outputs/daily/WS_daily_TEMP_detrended_{STATION}_{date}_dfu_repro.csv` |

## 8. Versioning

Below are the versions and settings of the software used to run these notebooks.

### 8.1 Software

| | Version |
|---|---|
| climakitae used for retrieval on the hub (both stations) | 1.6.0 |
| Python (steps 2-4) | 3.12.7 |
| xsdba | 0.7.0 |
| xarray | 2025.1.1 |
| pandas | 2.2.3 |
| numpy | 2.0.2 |

climakitae is only used to download the raw temperatures. Localization is done in our own notebook, so it does not depend on the climakitae version.

### 8.2 Data

**Archived result files**, all under `s3://climate-energy-forecast/orig_pipeline_rerun/outputs/`:

```
projections/hourlyTEMP_SSP3-7.0_Bakersfield Meadows Field (KBFL)_closestgridcell_3km.csv
projections/hourlyTEMP_SSP3-7.0_Burbank-Glendale-Pasadena Airport (KBUR)_closestgridcell_3km.csv
projections/hourlyTemp_SSP3-7.0_Bakersfield Meadows Field (KBFL)_3km_dfu_repro.csv
projections/hourlyTemp_SSP3-7.0_Burbank-Glendale-Pasadena Airport (KBUR)_3km_dfu_repro.csv
daily/WS_daily_TEMP_detrended_BAKERSFIELD_20261223_dfu_repro.csv
daily/WS_daily_TEMP_detrended_BURBANK_20261223_dfu_repro.csv
```

## Appendix: Reference Files

| File | Purpose |
|---|---|
| `Lumen detrending unmodified.ipynb` | DFU's original detrending notebook |
| `Lumen localize gridded WRF temperatures.ipynb` | DFU's original localization notebook |
| `script for ERA review.r` | DFU's original HDD/CDD script |
| `inputs/simulation_list_new_wrf.csv` | List of the four simulations in DFU's June 2024 results. The old core notebooks now read them from `variantsID_mapping_20240624.csv` instead. |

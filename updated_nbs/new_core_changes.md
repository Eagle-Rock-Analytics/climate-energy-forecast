# New Core Changes

In this document, we will go through why we suggest using `new_core` for future work utilizing climate projections, despite our ability to closely reproduce your results from before.

## Why we recommend new core

- **Efficiency:** `new_core` runs significantly faster on data retrieval and has a cleaner code interface of processors to work off of.
- **Clear reference period:** New core lets us set the localization period directly. We use 1981-2010 as a standard 30-year historical climate period.
- **More weather stations:** `new_core` uses HDP weather stations. This allows 15k+ QA/QC'ed weather stations to be used for more accurate localization.
- **Better records:** Output files list the station, method, window, software version (`xsdba`) and processing steps, which makes changes easier to document and trace.

<br>

### Changes to the notebooks

| | Original notebooks | New core |
|---|---|---|
| **climakitae interface** | `DataParameters` (old core) | `ClimateData` (new core) |
| **Notebooks** | Detrending and final data steps in one notebook | Split into `2_detrending.ipynb` and `3_final_data_manipulation.ipynb`, with saved checkpoints |
| **Settings** | Edited inside each notebook | Station and on/off switches set in one `CONTROLS` file |
| **Files** | Saved locally | Saved to S3 |
| **Variables downloaded** | Also precipitation, solar and wind, which were not used later | Temperature and relative humidity only |

<br>

### Changes that affect the results
Below we explore the changes in the results between `new_core` and the results in DFU's `data_20240624` dataset. Despite the listed differences below, **we still recommend these changes and new pipeline because it is more scientifically robust, reproducible, and transparent.**

| | DFU's 2024 run | New core |
|---|---|---|
| **Localization window** | 90 hours (about ±2 days) | 2,160 hours (90 days, ±45 days) |
| **Training period** | Jan 1980 - Aug 2014 | 1981-2010 |
| **Station data** | HadISD | HDP |
| **Grid cell** | Closest to the HadISD station location | Closest to the HDP station location. At Bakersfield this is the neighboring cell. |

<br>

## How it compares with DFU's 2024 results

These results are for Bakersfield across all 204 variants from 2022-2050. Differences are between the `new_core` run and the results in the DFU bucket. 

Individual days differ more than degree-day totals, mainly because new core uses a different training period, grid cell and localization window. Switching the station data to HDP has little effect.

<br>

## Effect of each change

Starting from DFU's settings, we changed one setting per run at Bakersfield. Each run keeps the changes above it, and every run is compared with DFU's original data.

| Run | Change | Daily mean | Daily high | Daily low | Total CDD65 | Total HDD65 |
|---|---|---|---|---|---|---|
| 1 | None: DFU's settings | 0.015°F | 0.045°F | 0.070°F | -0.01% | 0.00% |
| 2 | Station data: HadISD to HDP | 0.065°F | 0.220°F | 0.192°F | +0.14% | -0.11% |
| 3 | Training period: Jan 1980 - Aug 2014 to 1981-2010 | 0.470°F | 0.722°F | 0.632°F | +0.12% | +1.00% |
| 4 | Grid cell: new core's own choice | 0.894°F | 0.963°F | 1.377°F | +0.13% | -0.66% |
| 5 | Window: 90 to 2,160 hours | 1.477°F | 1.741°F | 1.889°F | -1.33% | -0.02% |

*Temperature columns show the standard deviation of daily differences from DFU, across all 204 variants for 2022-2050.*

The 90-day window has the largest effect on extremes. Compared with DFU, annual CDD80 is 4.0% lower (2.0% lower with the 90-hour window), annual HDD50 is 8.4% lower (1.0% lower), and the hottest day of each year averages 0.7°F cooler (0.1°F cooler).

These numbers show distance from DFU's results, not which settings are more accurate. The table and plots for the final setup (run 5), at Bakersfield and Fresno, are in `updated_nbs/4_compare_new_core_with_DFU.ipynb`.

<br>

## Results at two stations

We also ran the `new_core` setup for another station, Fresno, and compared the results side-by-side with Bakersfield.

| Difference from DFU | Bakersfield | Fresno |
|---|---|---|
| Daily mean, standard deviation | 1.48°F | 1.21°F |
| Daily high, standard deviation | 1.74°F | 1.58°F |
| Daily low, standard deviation | 1.89°F | 1.54°F |
| Total CDD65 | -1.3% | -3.1% |
| Total HDD65 | 0.0% | +1.4% |
| Annual CDD80, average of yearly medians | -4.0% | -10.0% |
| Annual HDD50, average of yearly medians | -8.4% | -2.1% |
| Hottest day of each year, average difference | -0.7°F | -0.7°F |

<br>

The pipeline itself is described in [new_core_pipeline.md](new_core_pipeline.md).

## To do
- [ ] Compare with more stations
- [ ] Add unit tests. Suggested first tests:
  - [ ] Time conversion from UTC to PST, for both temperature and humidity
  - [ ] The training period matches the years requested
  - [ ] Daily mean, high, low, CDD and HDD on a small example
  - [ ] Dew point on a small example with known answers
- [ ] Run dew point, and the planning areas once all stations are ready. Neither has been run since the time zone and station weight fixes.
- [ ] Convert temperature to °F when retrieving data in `1_retrieve_and_localize.ipynb` (`"convert_units": "degF"`), and remove the Kelvin conversion from `2_detrending.ipynb`. Existing files in S3 are in Kelvin, so convert or rerun them at the same time.

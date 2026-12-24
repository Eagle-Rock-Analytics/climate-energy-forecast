# Reproducing DFU's 2024 Climate Data

## 1. Introduction

This document describes how we re-generated DFU's detrended, localized temperature projections data in `data_20240624`. It holds projections for 19 California-area weather stations, covering 2022-2050. We focused on the daily station temperatures in the comparison plots because DFU builds many of its metrics from them, such as degree days and planning-area temperatures, so those downstream metrics should also match if the temperatures do.

Below are the findings of re-generating the pipeline to the best of our ability. Documentation of the data pipeline is described in [old_core_pipeline.md](orig_nbs/old_core_pipeline.md).

## 2. Our Findings

### General Comparisons

We have re-generated DFU's daily station temperatures at two stations so far, Bakersfield and Burbank. At both stations, our results closely reproduce DFU's, as shown below.

**Results.** Differences are our rerun minus DFU's `data_20240624`, across all 204 variants and 2,159,340 daily values per station. The standard deviation shows how spread out the signed differences are.

| Metric of comparison | Bakersfield | Burbank |
|---|---|---|
| Daily mean, standard deviation of differences | 0.015°F | 0.016°F | 
| Daily high, standard deviation of differences | 0.045°F | 0.056°F | 
| Daily low, standard deviation of differences | 0.070°F | 0.068°F |
| Total CDD, % difference | -0.009% | -0.001% | 
| Total HDD, % difference | -0.003% | -0.003% | 

<br>

![Bakersfield: differences between the rerun and DFU](figures/differences_bakersfield.png)

**Figure 1.** Bakersfield, comparing the re-run and DFU across all variants. Left: standard deviation of the differences by day of year. Middle: average difference by day of year. Right: distribution of daily mean differences. The dashed line is September 1.

![Burbank: differences between the rerun and DFU](figures/differences_burbank.png)

**Figure 2.** The same plots for Burbank.

### Downstream metrics

DFU's script turns daily temperatures into annual degree days, so we also compared those.

The degree-day thresholds and yearly medians follow DFU's `script for ERA review.r`. We also compared the hottest day of each year.

| | Bakersfield | Burbank |
|---|---|---|
| Annual CDD65, average of yearly medians | -0.02% | less than 0.01% |
| Annual HDD65, average of yearly medians | less than 0.01% | less than 0.01% |
| Largest difference at any of the eight thresholds | 0.02% (HDD50) | 0.22% (HDD50) |
| Hottest day of each year, largest difference | 0.001°F | 0.002°F |

Burbank averages only about 10 HDD50 per year, so its 0.22% is about 0.02 degree days.

<br>

![Annual CDD and HDD: rerun compared with DFU](figures/annual_cdd_hdd.png)

**Figure 3.** Annual CDD65 and HDD65, 2022-2050. The rerun median and the middle 80% of variants sit on top of DFU's.

<br>

![Difference in degree days at every threshold](figures/degree_day_thresholds.png)

**Figure 4.** Difference from DFU at each degree-day threshold (rerun - DFU).

## 3. Known Differences and Limits

- **Small step in September (Figure 5).** At both stations, the standard deviation of the differences from DFU rises from about 0.009°F in January-August to about 0.02°F in September-December (daily mean). The cause is unknown. Changing the training end date does not explain it. In September, daily lows and means also average slightly cooler than DFU's, by up to about 0.04°F. The effect on monthly CDD is about 0.1%.
- **A few larger misses.** Fewer than 1% of daily highs and lows differ by more than 0.5°F. The largest is 4.2°F, for a Bakersfield daily high. These mostly come from a small number of days that are reused across forecast years.
- **Stations checked:** 2 of 19 (Bakersfield and Burbank).
- **Other variables not yet checked against DFU:** hourly temperatures, planning-area results and dew point.
- **Regional results.** Planning-area and forecast-zone temperatures and degree days are weighted combinations of station results. Since the station results reproduce DFU's, we expect the regional metrics to match when the same weights are used. This has not yet been tested directly.

![Standard deviation of differences by month at both stations](figures/september_change.png)

**Figure 5.** Standard deviation of the differences from DFU by month. The dashed line marks the start of September.

<br>

## 4. Next Steps

- [ ] Check on more stations
- [ ] Check planning-area and dew point results
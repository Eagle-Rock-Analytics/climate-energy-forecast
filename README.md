# Improvements for a Transparent Climate-Informed Supply and Demand Energy Forecast

**Code for Eagle Rock Analytics' open-source climate data pipeline for inputs into energy forecasting**

*Motivation*
- To provide fully transparent climate data processing pipeline to prepare complex climate data inputs into CEC supply and demand forecast models
- To identify, diagnose, and provide solutions for sensitivity testing of pipeline components

---

## Two pipelines

| | Old core (`orig_nbs/`) | New core (`updated_nbs/`) |
|---|---|---|
| **Purpose** | Reproduces DFU's 2024 results | Recommended pipeline for future work |
| **Stations compared with DFU** | Bakersfield, Burbank | Bakersfield, Fresno |
| **How to run it** | [Old core guide](orig_nbs/README.md) | [New core guide](updated_nbs/README.md) |
| **Results** | [Reproduction document](DFU_Reproduction_Documentation_Layout.md) | [new_core_changes.md](updated_nbs/new_core_changes.md) |

Both pipelines download climate model temperatures, adjust them to a weather station, remove the climate trend to build 204 weather variants, and calculate daily temperatures and cooling and heating degree days (CDD and HDD).

## Repository Structure
```
climate-energy-forecast/
├── orig_nbs/       # Old core notebooks, guide and environment
├── updated_nbs/    # New core notebooks, guide and environment
├── inputs/         # Station list, weather variants, simulations and other input tables
├── figures/        # Figures used in the documents
├── CONTROLS        # Settings for the new core notebooks, such as the station
└── DFU_Reproduction_Documentation_Layout.md   # How closely old core reproduces DFU's results
```

Notebooks are numbered in the order they run. Notebooks without a number are DFU's originals, kept for reference.

> [!WARNING]
> This project is under active development. v1.0.

---
## Installation Instructions

Each pipeline has its own environment. They are the same except for the climakitae version. From the main folder, create the one you need:

```
conda env create -f orig_nbs/environment_old_core.yml
conda activate dfu-old-core
```

```
conda env create -f updated_nbs/environment_new_core.yml
conda activate dfu-new-core
```

The notebooks read and write files in the `climate-energy-forecast` S3 bucket, so AWS access to that bucket is required.

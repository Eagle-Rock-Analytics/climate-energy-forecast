library(tidyverse)
library(readxl)
library(lubridate)

# script for processing lumen's detrended daily WS temperature libraries into 
# fz- and pa-level annual hdd/cdd projections. 

#--------- files ------------

in_weights <- "./station_weights_2025-07-02.xlsx"
ws_daily_temp_path <- "../20230922/WS_daily_TEMP_detrended"

#--------- read data ------------

# station weights for fz/pa aggregation
weights <- read_xlsx(in_weights, 
                     sheet="weights", 
                     col_name=TRUE) %>%
   rename(forecast_zone = "FZ")

# folder should contain one file of daily temperature stats for each station
filenames_list <- list.files(path = ws_daily_temp_path, 
                             pattern = "*.csv",
                             full.names = TRUE)
# read daily temperature data
ws_daily_temps <- lapply(filenames_list, read.csv) %>%
   bind_rows() %>%
   select(-c(TEMP_MAX,TEMP_MIN,TEMP_MEAN)) 

# calculate daily hdd/cdd for different thresholds 
ws_daily_temps <- ws_daily_temps %>%
   mutate(
      CDD70 = if_else((TEMP_AVG > 70),(TEMP_AVG-70),0),
      CDD75 = if_else((TEMP_AVG > 75),(TEMP_AVG-75),0),
      CDD80 = if_else((TEMP_AVG > 80),(TEMP_AVG-80),0),
      HDD60 = if_else((TEMP_AVG < 60),(60-TEMP_AVG),0),
      HDD55 = if_else((TEMP_AVG < 55),(55-TEMP_AVG),0),
      HDD50 = if_else((TEMP_AVG < 50),(50-TEMP_AVG),0),
      MONTH = month(forecastDate_PST),
      YEAR = year(forecastDate_PST)
   ) 

#--------- process data ------------

# script will default to electricity station weights unless run_gas is TRUE
run_gas <- FALSE

# script will default to forecast zone calculations unless run_planning_area is TRUE
run_planning_area <- FALSE

ZONE <- ifelse(run_gas,"GAS_PA_NAME",ifelse(run_planning_area,"PA_NAME","forecast_zone"))
WEIGHT <- ifelse(run_gas,"GAS_PA_WEIGHT",ifelse(run_planning_area,"ELEC_PA_WEIGHT","ELEC_FZ_WEIGHT"))

# join station weights
ws_daily_temps <- ws_daily_temps %>% 
   left_join(weights %>%
                select(PA_NAME,
                       GAS_PA_NAME,
                       forecast_zone,
                       STATION,
                       MONTH,
                       ELEC_PA_WEIGHT,
                       ELEC_FZ_WEIGHT,
                       GAS_PA_WEIGHT),
             by = c("STATION","MONTH"),
             relationship = "many-to-many")

# apply station weights
ws_daily_temps <- ws_daily_temps %>%
   mutate(across(CDD65:HDD50, ~ .x * !!as.name(WEIGHT)))

# determine annual degree days for each geography, variant and year
dd_variant <- ws_daily_temps %>%
   group_by(!!as.name(ZONE),variantID,YEAR) %>%
   summarize(across(CDD65:HDD50, sum)) %>%
   ungroup()

rm(ws_daily_temps)
gc()

#--------- develop annual series ------------

# for each degree day variable, geography and year, find the median across variants
dd_year <- dd_variant %>%
   group_by(!!as.name(ZONE),YEAR) %>%
   summarize(across(CDD65:HDD50, median)) %>%
   ungroup()

#--------- smooth lumen data ------------

# at the end of this section, dd_year_long will have two versions of the degree
# day projections. the first (method="median") will contain the median value of 
# annual degree days across all variants. the second (method="poly2") will be
# a smoothed version of that series arrived at by fitting a second-order polynomial

# format annual degree day df
dd_year_long <- dd_year %>%
   pivot_longer(CDD65:HDD50,names_to = "statistic",values_to = "degree_days") %>%
   mutate(method = "median") %>%
   select(method,
          !!as.name(ZONE),
          statistic,
          year = YEAR,
          degree_days) %>%
   arrange(!!as.name(ZONE),
           statistic,
           year)

# append a fitted (2nd order polynomial) version of the data
dd_year_long <- dd_year_long %>%
   group_by(!!as.name(ZONE),
            statistic) %>%
   group_modify(
      ~ data.frame(method = "poly2",
                   year = .x$year,
                   degree_days = fitted(lm(degree_days ~ year + I(year^2), data = .x))
      )
   ) %>%
   bind_rows(
      dd_year_long
   )

#--------- write to file ------------

dd_year_long %>%
   filter(method == "poly2") %>%
   select(-method) %>%
   pivot_wider(names_from = "statistic", values_from = "degree_days") %>%
   write.csv(file = paste("./output/cc_degree_days_lumen_",
                          ifelse(run_planning_area,"PA","FZ"),
                          "_2023_",
                          ifelse(run_gas,"gas","elec"),
                          "_wide.csv",
                          sep=""),
             row.names=FALSE)

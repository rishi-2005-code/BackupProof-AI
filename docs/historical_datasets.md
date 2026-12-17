# Step 52 — historical evidence

Three fixed winter windows (14–16 January 2024, 2025, 2026) in each of the four supported cities. These are reproducible comparison dates, not a claim that every city experienced a documented fog disaster on those dates. Request on demand, 12 possible combinations, cached per process for 24 hours if complete and five minutes otherwise. No paid AWS resources.

Environmental sources:
- ERA5 historical weather reanalysis via https://open-meteo.com/en/docs/historical-weather-api (temperature, relative humidity, precipitation).
- Archived weather-model forecasts via https://open-meteo.com/en/docs/historical-forecast-api (visibility). A value below 1 km is an indicative low-visibility threshold, not confirmed fog or a direct observation.
- Copernicus CAMS global archived forecast data via https://open-meteo.com/en/docs/air-quality-api (US AQI, PM2.5, PM10). Native resolution differs from the weather dataset. Hourly API values are model estimates; not CPCB Indian AQI or direct monitor readings.
- All joined by exact IST hour. Missing, malformed or out-of-range fields remain null; source failures are shown. No data imputation. Download CSV and accompanying JSON with source URLs and retrieval timestamps. Educational noncommercial use subject to API terms.

Public healthcare activity is transcribed from the linked institutional reports in the catalog. KGMU Pediatrics is departmental; Delhi is one hospital; Shimla is IGMC plus KNSH, with rounded lakh counts; Mumbai is KEM. Do not compare these as citywide populations or infer matched hourly demand. Annual OPD attendance cannot calibrate capacity, unmet demand, or weather disruption. The older UP statewide aggregate remains separate in the existing evidence module.

Replay is permitted only when all 72 temperature, visibility and US AQI values exist. It uses the existing illustrative reference plan with no forced outage. Outputs are scenario analysis using archived environmental inputs, not a clinical backtest. No measured hospital outcomes are joined. Next step requires held-out environmental sensitivity/robustness evaluation and, separately, matched non-identifiable hospital outcome records for empirical validation.

Automated tests use injected fixture data, not network access. Actual archive availability and historical replay must be checked on the Mac. Missing historical visibility or AQI must not be disguised as live measurements or replaced with fabricated data.

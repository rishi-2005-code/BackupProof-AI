# Forecast acceptance protocol — hackathon release

This is an internal, reproducible **retrospective** experiment on official SMIMER aggregate attendance. The 2024 and January–February 2025 holdouts have previously been examined. No prospective, external, clinical or multi-hospital validation claim is made. No hospital outcomes are manufactured.

## Eight bounded improvements

1. Twelve expanding origins (Jan–Dec 2023), at least 12 earlier months each, using only information available before the prediction month.
2. Research candidate gate: at least 5% lower rolling MAE than persistence and no higher worst absolute error. Freeze selection using only 2023 folds; refit using 2022–23; evaluate one-step on 2024 and two 2025 months. If nothing qualifies, retain persistence. No automatic clinical/optimizer adoption.
3. Cold and high-PM2.5 retrospective month subsets, based on the 2023 lower and upper quartiles respectively. Same-month environmental observations label subsets only; not forecast features. Fewer than two matching months is insufficient, and absence of real sources is unavailable.
4. Prefix-only fit and future-label perturbation test. The first holdout forecast and training candidate selection must not depend on holdout labels. Later one-step forecasts use earlier realized attendance.
5. Persistence baseline intervals at nominal 80%, 90%, 95%, from 12 pre-holdout absolute errors. Rank ceil((n+1)q); if rank > n, no finite interval is supported. Time dependence precludes nominal coverage guarantees. These are not bands for the selected candidate.
6. Missing-source fault sensitivity: mask each environmental variable in every third 2024 month; fall back to matched-window non-environmental ridge, never fill observations. Compare complete, partial and all-missing results on the same actual attendance targets. Masking is simulated failure, not observed missingness.
7. Model card with intended/excluded uses, sample and external validity limitations, decision policy, observed results.
8. ZIP research package with exact release commit, raw official attendance CSV, retrieved monthly environmental summaries and provenance, dependency versions, protocol, model card, deterministic results and hashes. CI verifies all checksums and reruns the calculations from the ZIP offline. This is internal reproducibility, not external replication or redistribution of raw environmental archives.

Run `python -m scripts.verify_science_centre` after installing requirements. Reproduce the generated package using `python -m scripts.reproduce_forecast_assurance artifacts/forecast-assurance-package.zip` at the recorded commit. External archive availability is reported explicitly. No future data, synthetic data substitutions or paid services are required.

The model card and evidence are available in Scientific Evidence Centre → Forecast acceptance. Preserve the stable prototype, use human approval, and avoid operational or clinical claims. Further independent geographic validation, ground station matching and measured intervention outcomes require new data.

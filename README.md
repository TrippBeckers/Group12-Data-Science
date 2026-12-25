# Group12-Data-Science

This is the Repo for group 12 in the course Introduction to Data Science at Isik Universitie

## Project: Earthquakes in Türkiye (AFAD catalogue, 2015–2026)

| Milestone       | Files                                                                                                                                                                                                                                                                           |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Data collection | `data/raw/earthquake_rawData.csv` (AFAD event-catalogue CSV export of 6 Dec 2026, unchanged), `first_look.ipynb` (reads the raw file only and reproduces the numbers of the collection report)                                                                                  |
| Preprocessing   | `preprocessing.ipynb` → `data/cleaned/earthquake_cleaned.csv` (+ `.parquet`), `data/cleaned/mainshocks.csv`, `data/cleaned/mc_estimates.csv`, `data/cleaned/preprocessing_log.md`, `figures/figP*.png`                                                                          |
| Analysis        | `analysis.ipynb` (RQ1 regional statistics and b-values, RQ2 Wilcoxon rate tests, radial density and Omori–Utsu fits, RQ3 block-CV classification with baselines and ablation) → `data/results/*.csv`, `data/results/summary.txt`, `figures/fig1–fig8` and `figures/figS1–figS2` |

Run the notebooks from the repository root. `preprocessing.ipynb` never changes the raw file and rewrites every file in
`data/cleaned/` on each run (about 20 seconds). Requirements: pandas, numpy, matplotlib, scikit-learn, scipy, numba, pyarrow, tabulate. `analysis.ipynb` runs in about one minute.

The data come only from AFAD (Afet ve Acil Durum Yönetimi Başkanlığı, deprem.afad.gov.tr/event-catalog); please cite AFAD
in every output.

`fetch_earthquakes.py` is an early experiment (AFAD latest-1,000 service + USGS + EMSC). It is **not** used: the project
uses the single AFAD export described in the data collection report.

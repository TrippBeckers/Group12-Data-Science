# Data Collection Report: Earthquakes in Türkiye

**AIEN4101 Introduction to Data Science, Fall 2026 · Riyad Larbaoui, Tripp Beckers, Salma Zoubai · Milestone 2: Data collection (5 %)**

## 1. Summary

| Item | Result |
|---|---|
| Source | AFAD (Disaster and Emergency Management Presidency) earthquake catalogue, <https://deprem.afad.gov.tr/event-catalog>; the public web service is `https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter` |
| Collection period | 11 December 2026 (API checks 14:00–15:10 UTC; catalogue export downloaded 15:36–15:39 UTC; raw files registered 15:43 UTC) |
| Period covered | 1 January 2015 00:00 UTC – 30 November 2026 23:59 UTC (143 months) |
| Spatial scope | Bounding box 35.5–42.5 °N, 25.2–45.2 °E. The regional polygon and the 50 km coastal buffer are applied in preprocessing |
| Rows in the raw export | 393,129 |
| Unique events | 393,129 (no duplicate eventID, no duplicate origin time and epicentre) |
| Target (≥ 50,000) | **Reached** — 7.9 times the target |
| Raw data files | `data/raw/afad_manual/data.csv` (UTF-8 with BOM, comma-separated, 34.6 MiB) and `data/raw/afad/afad_2026-12.json` (JSON, 306 KiB) |
| Changes to the raw files | **None.** Every file is stored exactly as delivered; all cleaning happens in the preprocessing milestone |

## 2. Procedure

- **API check (11 Dec, 14:00–15:10 UTC).** A single test request was sent to the window of the Pazarcık mainshock, `2023-02-06T00:00:00` → `2023-02-06T02:00:00`, with the project bounding box. The response was HTTP 200 but empty. Further probes established three facts, all recorded in `logs/api_check.md`:
  - the address given in the proposal (`https://deprem.afad.gov.tr/apiv2/event/filter`) now answers with a **302 redirect**; the working host is `servisnet.afad.gov.tr`;
  - the service accepts `start`, `end`, `minlat`, `maxlat`, `minlon`, `maxlon`, `mindepth`, `maxdepth`, `minmag`, `maxmag`, `magtype`, `limit`, `offset`, `orderby`, `format` and `eventid`, but the October 2026 revision of the documentation states that it serves **only the latest 1 000 earthquakes**; `start`/`end` are still validated but return nothing before the rolling window;
  - the rolling window was measured: `limit=1000` returned 974 events covering 1–11 December 2026, while `offset=1000`, `offset=5000` and `offset=50000` all returned an empty list. The **result cap is therefore 1 000 events per call and 1 000 events in total**.
- **Nature of `date`.** All timestamps are **UTC**; Turkish local time is UTC+3. This was confirmed by the documentation and by three events in the data (Pazarcık at 01:17:32 UTC = 04:17:32 local, Elazığ at 17:55:11 UTC = 20:55:11 local, Samos at 11:51:23 UTC = 14:51:23 local). No raw timestamp was converted.
- **Collection code (`scripts/collect_afad.py`).** The script generates the 143 monthly chunks, sends one request at a time with a 2.5 s pause, retries up to four times (5, 15, 45, 120 s) on network errors, 429 and 5xx, writes each response byte for byte to `data/raw/afad/`, and appends one line per chunk to `logs/manifest.csv` (URL, HTTP status, rows, bytes, sha256, retrieval time, attempts, method). A chunk that reaches the cap or times out is split into weeks, then into days; every split is written to `logs/splits.csv`. A chunk already present in the manifest with a matching sha256 is skipped, so the collection is resumable. A `--dry-run` prints the 143 planned requests.
- **Automated run (11 Dec, 15:06 UTC).** Because the service no longer exposes history, the script was run on the only window it can serve, 1–11 December 2026. It returned 974 events in one request (HTTP 200, 313,316 bytes, 1 attempt). A second run skipped the chunk after verifying its sha256, which confirms the resume logic.
- **Manual catalogue export (11 Dec, 15:36–15:39 UTC).** The 2015–2026 history was exported from the catalogue page: date range `2015-01-01 00:00` → `2026-11-30 23:59` in the **UTC** time zone, latitude range 35.5–42.5, longitude range 25.2–45.2, depth and magnitude left empty, catalogue type *Just Catalog*. The page was filtered before downloading so that the export contains only events inside the bounding box. The CSV file was written to `data/raw/afad_manual/data.csv` and the Excel copy of the same download to `data/raw/afad_manual/data.xlsx`.
- **Registration (11 Dec, 15:43 UTC).** `scripts/import_afad_manual.py` computed the sha256 (`68b8448a…150017`), checked the period, the bounding box (0 rows outside) and the identifiers (393,129 unique), and appended a `method=manual_csv` line to `logs/manifest.csv`. It never writes to the exported file.
- **First look (11 Dec, 15:48 UTC).** `notebooks/first_look.ipynb` was executed from the raw files only and produced every number, table and figure of this report.
- **Deviations from the proposal.** The proposal planned an automated monthly extraction for the whole period. The October 2026 change to the AFAD service made that impossible, so the history comes from the manual catalogue export and the automated script documents and captures the service's current window. The 2015–2026 history, the bounding box, the absence of a magnitude filter and the target size are exactly as proposed. The deviation is reported here and in Section 7.

## 3. Row accounting

Every row of the raw export is accounted for. Rows are only flagged here; they are removed in preprocessing.

| Rows | Count | How identified |
|---|---|---|
| Raw export | 393,129 | every row of `data.csv` |
| Duplicate eventID | 0 | `EventID` repeated in two rows |
| Same date + coordinates, different eventID | 0 | identical origin time and epicentre under different identifiers |
| Updated by AFAD (`isEventUpdate`) | n/a | the flag exists only in the API response; the export does not carry it |
| Outside the bounding box | 0 | latitude 35.5–42.5, longitude 25.2–45.2 |
| Without magnitude | 0 | `Magnitude` empty |
| Without depth | 0 | `Depth` empty |
| Unique events | 393,129 | 393,129 − 0 − 0 |

The export is a single query, not a concatenation of overlapping chunks, so it contains no duplicate rows by construction. The automated JSON file was not merged into the export: it starts on 1 December 2026, one day after the project period ends, and merging it would only add out-of-period rows.

## 4. Data card

| Field | Value |
|---|---|
| Name | AFAD earthquake catalogue, Türkiye and the surrounding 50 km buffer, 2015–2026 |
| Collected by | Riyad Larbaoui (milestone lead), Tripp Beckers, Salma Zoubai — AIEN4101, Fall 2026, Group 12 |
| Source and attribution | AFAD, Disaster and Emergency Management Presidency, earthquake event catalogue, <https://deprem.afad.gov.tr/event-catalog> and the public web service `https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter`. AFAD publishes no explicit reuse licence on the page; the catalogue is public and is cited as the source in this report and under every figure |
| Method | manual download of the catalogue page export (2015–2026) plus automated requests to the public web service (current window, `scripts/collect_afad.py`) |
| Scope | 1 Jan 2015 – 30 Nov 2026, bounding box 35.5–42.5 °N / 25.2–45.2 °E, no magnitude filter (Mc is estimated later). The box also contains events in Greece, Bulgaria, Georgia, Armenia, Iran, Iraq, Syria and the Aegean and Mediterranean seas |
| Unit of observation | one row = one seismic event as reported by AFAD |
| Size | 393,129 rows × 9 columns; 34.6 MiB CSV; 2 entries in the manifest (one manual export, one API chunk) |
| Columns | `Date`, `Longitude`, `Latitude`, `Depth`, `Rms`, `Type`, `Magnitude`, `Location`, `EventID` (Appendix A) |
| Time zone of timestamps | UTC; Turkish local time = UTC + 3 h |
| Magnitude types | ML 387,407 (98.54 %), Mw 3,317 (0.84 %), MW 2,218 (0.56 %), Md 187 (0.05 %); exactly one magnitude per event |
| Personal data | none: only geophysical measurements and place names |
| Storage and access | `data/raw/afad_manual/data.csv` and `data/raw/afad/afad_2026-12.json`, both unchanged; sha256 of every file in `logs/manifest.csv` |
| Licence / use | course project only; AFAD is cited in the report and in every figure; the data is not redistributed outside the course |
| Known limitations | mixed magnitude types and inconsistent spelling (`Mw` / `MW`); 38.9 % of depths fixed at exactly 7.0 km; short-term incompleteness of small events right after the 2023 mainshocks; the station network and reporting practice change over eleven years; the bounding box includes neighbouring countries (Section 6) |

## 5. What was collected?

![Figure 1. Earthquakes per month in the AFAD catalogue, 2015–2026. The three labelled sequences are the Elazığ (Sivrice) earthquake of 24 January 2020, the Samos–İzmir earthquake of 30 October 2020 and the Kahramanmaraş earthquakes of 6 February 2023. Source: AFAD.](figures/fig1_events_per_month.png){width=100%}

The catalogue contains 143 complete months. The quietest month is June 2019 with 1,188 events; the busiest is February 2023 with 14,197 events, twelve times the quietest month.

| Year | Events | Share |
|---|---|---|
| 2015 | 21,338 | 5.43 % |
| 2016 | 19,933 | 5.07 % |
| 2017 | 37,786 | 9.61 % |
| 2018 | 22,272 | 5.67 % |
| 2019 | 22,835 | 5.81 % |
| 2020 | 32,895 | 8.37 % |
| 2021 | 23,186 | 5.90 % |
| 2022 | 20,434 | 5.20 % |
| 2023 | 73,947 | 18.81 % |
| 2024 | 31,912 | 8.12 % |
| 2025 | 53,167 | 13.52 % |
| 2026 (to 30 Nov) | 33,424 | 8.50 % |

| Magnitude type | Events | Share |
|---|---|---|
| ML | 387,407 | 98.54 % |
| Mw | 3,317 | 0.84 % |
| MW | 2,218 | 0.56 % |
| Md | 187 | 0.05 % |
| Total | 393,129 | 100 % |

![Figure 2. Magnitude distribution of the raw catalogue, log scale, before any magnitude of completeness is applied. Source: AFAD.](figures/fig2_magnitude_histogram.png){width=72%}

Magnitudes range from 0.0 to 7.7 with a median of 1.6. Three quarters of the rows (74.0 %) are below M 2.0, 2,367 events are M 4.0 or larger and 183 are M 5.0 or larger.

![Figure 3. Raw epicentres inside the bounding box. The box is drawn around Türkiye and its coastal buffer; no country filter is applied at this stage. Source: AFAD.](figures/fig3_epicentre_map.png){width=80%}

| Benchmark event | Expected (UTC) | Expected M | Found | AFAD time (UTC) | AFAD time (local) | AFAD M | Type |
|---|---|---|---|---|---|---|---|
| Elazığ (Sivrice) | 24 Jan 2020, 17:55 | 6.8 | yes | 17:55:11 | 20:55:11 | 6.8 | Mw |
| Samos–İzmir | 30 Oct 2020, 11:51 | 6.6–7.0 | yes | 11:51:23 | 14:51:23 | 6.6 | Mw |
| Pazarcık (Kahramanmaraş) | 6 Feb 2023, 01:17 | 7.7 | yes | 01:17:32 | 04:17:32 | 7.7 | MW |
| Elbistan (Kahramanmaraş) | 6 Feb 2023, 10:24 | 7.6 | yes | 10:24:47 | 13:24:47 | 7.6 | MW |

All four benchmark events are present, with the expected times to within a minute and the expected magnitudes to within 0.1.

The 2023 calendar year alone holds 73,947 events, 18.81 % of the whole catalogue, and the three months February–April 2023 hold 37,273 events (9.5 %). The 2025 count (53,167) is the second highest of the period; whether this reflects a real increase in activity or a change in network sensitivity is a question for preprocessing and is not interpreted here. The catalogue is a record of what AFAD reported, not a measure of what the ground did.

## 6. Known data-quality issues (not fixed yet)

Each issue is measured on the raw rows and illustrated with real values. Every one of them goes into the preprocessing log with a decision.

| Column | Issue | Rows | Examples |
|---|---|---|---|
| `Depth` | exactly 7.0 km, a default-looking value | 152,799 (38.87 %) | `Ege Denizi - [14.79 km] Bodrum (Muğla)`, `Aladağ (Adana)`, `Sincik (Adıyaman)` |
| `Depth` | within ±0.1 km of 7 km | 241,221 (61.35 %) | 7.06, 7.01, 6.99, 6.95 |
| `Depth` | exactly 5.0 km / 10.0 km, other default-looking values | 143 / 148 | `Marmara Denizi`, `Hani (Diyarbakır)` |
| `Magnitude` / `Type` | mixed magnitude types and inconsistent spelling | all rows | ML, Mw, **MW** (2,218 rows), Md |
| `EventID` | duplicate identifiers | 0 | — |
| `Date` | day-first format `dd.mm.yyyy HH:MM:SS`, UTC | all 393,129 | `06.02.2023 01:17:32` |
| `Latitude` / `Longitude` | events in neighbouring countries inside the box | ≈ 6,950 | İran 2,224 · Irak 1,116 · Suriye 1,250 · Gürcistan 1,431 · Ermenistan 619 · Bulgaristan 262 · Yunanistan 50 |
| all columns | missing values | 0 | — |
| `Magnitude` | dip in small events right after the 2023 mainshocks | see below | 51–58 events per day below M 2 before 6 Feb, 17 on 6 Feb |

The depth issue is the most serious. The median depth is exactly 7.0 km and the interquartile range is 7.00–7.12 km, so more than three fifths of the catalogue carries a value that cannot be a free measurement. Any depth-based analysis (RQ1, RQ3) has to treat these rows explicitly.

The magnitude-type issue is smaller but real: 98.5 % of the events use ML, while the four largest events carry Mw/MW. The two spellings of Mw are the same type written differently and will be normalised in preprocessing, not here.

The small-event dip is the expected short-term incompleteness after a very large earthquake. On 5 February 2023 the catalogue contains 51 events below M 2; on 6 February, while the total jumps to 576 events, only 17 are below M 2, and 25 on 7 February. The threshold recovers over the following days. This is a recording effect, not a physical absence of small earthquakes, and it will constrain the Omori–Utsu fitting window.

## 7. Lessons learned

- **Check the service contract before planning the extraction.** The proposal assumed that the AFAD web service would serve eleven years of history in monthly chunks. The October 2026 revision reduced it to the latest 1 000 events, and a single test request was enough to discover it. The probe cost two minutes; discovering it after 143 requests would have cost the milestone.
- **Keep one canonical raw file per download.** The catalogue page offers CSV and Excel; both copies of the same export were downloaded and are byte-different but row-identical. Only the CSV is read, and the notebook refuses to count both, because loading both would silently double every row.
- **Verify the time zone on a known event, not on the first row.** The Pazarcık event at 01:17 UTC (04:17 local) is an unambiguous marker. The documentation, the API response and the export all agree on UTC, and the report can now state it with evidence.
- **Profile the export's format immediately.** The export uses `dd.mm.yyyy HH:MM:SS`, UTF-8 with a byte-order mark and two spellings of Mw. A default date parser returns missing values on the first row; an explicit parser and an explicit encoding avoid a silent loss of 393,129 rows.
- **Treat depth as a reported field, not a measured one.** Almost two thirds of the values sit within 0.1 km of 7 km. The preprocessing milestone must decide how to use them, and the report of the analysis must say so.

## 8. Files of this milestone

| File | Content |
|---|---|
| `data/raw/afad_manual/data.csv` | raw catalogue export, unchanged (393,129 rows, UTF-8 with BOM) |
| `data/raw/afad_manual/data.xlsx` | the same export in Excel format, unchanged |
| `data/raw/afad/afad_2026-12.json` | raw response of the public web service, 1–11 Dec 2026, unchanged |
| `logs/manifest.csv` | one row per file and per chunk: dates, URL, HTTP status, rows, bytes, sha256, retrieval time, method |
| `logs/api_check.md` | parameters accepted, fields returned, time zone and result cap of the service |
| `scripts/collect_afad.py` | collection code: monthly chunks, pauses, retries, splitting, resume, sha256 |
| `scripts/import_afad_manual.py` | registers the manual export in the manifest without modifying it |
| `notebooks/first_look.ipynb` | reproduces the row accounting, the tables of Sections 3, 5 and 6, the figures and the benchmark check |
| `reports/AIEN4101_Earthquakes_Data_Collection_Report.docx` | this report |
| `reports/tables/*.csv`, `reports/tables/summary.json` | every number used in this report, exported by the notebook |

## Appendix A. Fields of the raw data

| # | Field | Type | Unit | Description | Example |
|---|---|---|---|---|---|
| 1 | `Date` | timestamp | UTC | origin time of the event | `06.02.2023 01:17:32` |
| 2 | `Longitude` | decimal | degrees east | epicentre longitude | `37.27728` |
| 3 | `Latitude` | decimal | degrees north | epicentre latitude | `37.03996` |
| 4 | `Depth` | decimal | km | focal depth as reported by AFAD | `8.60` |
| 5 | `Rms` | decimal | s | root-mean-square residual of the location | `1.92` |
| 6 | `Type` | text | — | magnitude type | `MW` |
| 7 | `Magnitude` | decimal | — | magnitude value | `7.7` |
| 8 | `Location` | text | — | nearest settlement or region, as reported | `Pazarcık (Kahramanmaraş)` |
| 9 | `EventID` | integer | — | AFAD event identifier, unique in the export | `543428` |

The JSON response of the web service carries the same information plus `country`, `province`, `district`, `neighborhood`, `isEventUpdate` and `lastUpdateDate`. These extra fields exist only in the API file, not in the catalogue export, which is why they are not part of the project dataset.

## Appendix B. Exact API request

One complete example, for the test window of the Pazarcık mainshock:

```
https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter
  ?start=2023-02-06T00:00:00
  &end=2023-02-06T02:00:00
  &minlat=35.5&maxlat=42.5&minlon=25.2&maxlon=45.2
  &format=json
```

Parameters used by `scripts/collect_afad.py`:

| Parameter | Value | Meaning |
|---|---|---|
| `start`, `end` | `YYYY-MM-DDThh:mm:ss` | origin-time window, UTC |
| `minlat`, `maxlat` | 35.5, 42.5 | latitude bounds |
| `minlon`, `maxlon` | 25.2, 45.2 | longitude bounds |
| `format` | `json` | response format (`json`, `xml`, `csv`, `kml`, `geojson`) |
| `limit` | implicit 1,000 | maximum rows per call (1–1000) |
| `offset` | not used | paging, but the service keeps only 1 000 events in total |

A `User-Agent` identifying the team is sent with every request, requests are spaced by 2.5 s, and the service is queried only from the public endpoint.

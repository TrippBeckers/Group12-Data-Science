# Data Collection Report: Earthquakes in Türkiye

**AIEN4101 Introduction to Data Science, Fall 2026 · Riyad Larbaoui, Tripp Beckers, Salma Zoubai · Milestone 2: Data collection (5 %)**

## 1. Summary

| Item | Result |
|---|---|
| Workflow step | **Acquire (A)**, first step of the ASEMIC workflow (Huber, Ch. 8); Scrub is the next milestone, so no row is corrected here |
| Source | AFAD (Disaster and Emergency Management Presidency) earthquake catalogue, <https://deprem.afad.gov.tr/event-catalog>; web service in Appendix B |
| Collection period | 11 December 2026, 14:00–15:48 UTC |
| Period and scope | 1 January 2015 00:00 – 30 November 2026 23:59 UTC (143 months), box 35.5–42.5 °N / 25.2–45.2 °E; polygon and 50 km coastal buffer applied in preprocessing |
| Rows / unique events | 393,129 / 393,129 (no duplicate eventID or epicentre; 195 suspected near-duplicates flagged in Section 6) |
| Target (≥ 50,000) | **Reached** — 7.9 times the target |
| Raw files | `data/raw/afad_manual/data.csv` (34.6 MiB, UTF-8 with BOM) and `data/raw/afad/afad_2026-12.json` (306 KiB); both unchanged, sha256 in `logs/manifest.csv` |

## 2. Procedure

This milestone executes step **A (Acquire)** of the ASEMIC workflow: obtain the raw data and record how it was obtained. Scrub is Milestone 3, so every problem below is measured, logged and left in the data.

- **API check (11 Dec, 14:00–15:10 UTC).** One test request on the Pazarcık window (`2023-02-06T00:00:00` → `02:00:00`) with the bounding box returned HTTP 200 and an empty list. The probes recorded in `logs/api_check.md` established three facts: the proposal's host `deprem.afad.gov.tr/apiv2/event/filter` now answers with a **302 redirect**, and the working host is `servisnet.afad.gov.tr`; the service accepts the documented filters (`start`, `end`, `minlat`, `maxlat`, `minlon`, `maxlon`, `mindepth`, `maxdepth`, `minmag`, `maxmag`, `magtype`, `limit`, `offset`, `orderby`, `format`, `eventid`) but the October 2026 documentation limits it to the **latest 1,000 events**; `limit=1000` returned 974 events for 1–11 December 2026, while `offset=1000`, `5000` and `50000` returned nothing, so the cap is **1,000 events in total**.
- **Time zone.** All timestamps are UTC (local = UTC+3), confirmed by the documentation and by three known events (Pazarcık 01:17:32 → 04:17:32, Elazığ 17:55:11 → 20:55:11, Samos 11:51:23 → 14:51:23); no raw timestamp was converted.
- **Collection code.** `scripts/collect_afad.py` plans the 143 monthly chunks, sends one request at a time with a 2.5 s pause and a timeout, retries four times (5, 15, 45, 120 s) on network errors, 429 and 5xx, stores each response byte for byte, and logs URL, status, rows, bytes, sha256, time and method to `logs/manifest.csv`. A chunk that reaches the cap or times out is split into weeks, then days (`logs/splits.csv`); a chunk already logged with the same sha256 is skipped, so the run resumes. `--dry-run` prints the 143 planned requests.
- **Automated run (15:06 UTC).** Run on the only window the service still serves, 1–11 December 2026: 974 events in one request (HTTP 200, 313,316 bytes, one attempt). A second run skipped the chunk after verifying its sha256.
- **Manual export (15:36–15:39 UTC).** The 2015–2026 history was exported from the catalogue page with date range 2015-01-01 00:00 → 2026-11-30 23:59 in **UTC**, latitude 35.5–42.5, longitude 25.2–45.2, no depth or magnitude filter, catalogue type *Just Catalog*; the page was filtered before downloading, so the export holds only events inside the box. The CSV went to `data/raw/afad_manual/data.csv` and the Excel copy of the same download to `data.xlsx`.
- **Registration and first look (15:43–15:48 UTC).** `scripts/import_afad_manual.py` computed the sha256 (`68b8448a…150017`), checked the period, the box (0 rows outside) and the identifiers (393,129 unique), and appended a `method=manual_csv` line to the manifest without touching the file. `notebooks/first_look.ipynb` then produced every number and figure of this report from the raw files alone.
- **Deviation from the proposal.** The proposal planned an automated monthly extraction for the whole period; the October 2026 revision of the service made that impossible. The history therefore comes from the catalogue export, and the automated script documents the service's current window. The period, the box, the absence of a magnitude filter and the target size are exactly as proposed.

## 3. Row accounting

Every row of the raw export is accounted for. Rows are only flagged here; they are removed in preprocessing.

| Rows | Count | How identified |
|---|---|---|
| Raw export | 393,129 | every row of `data.csv` |
| Duplicate eventID | 0 | `EventID` repeated in two rows |
| Same date + coordinates, different eventID | 0 | identical origin time and epicentre under different identifiers |
| Same origin second and place name, different eventID | 195 | suspected near-duplicate (re-location); kept and flagged in Section 6 |
| Updated by AFAD (`isEventUpdate`) | n/a | the flag exists only in the API response |
| Outside the bounding box | 0 | latitude 35.5–42.5, longitude 25.2–45.2 |
| Without magnitude | 0 | `Magnitude` empty |
| Without depth | 0 | `Depth` empty |
| Unique events | 393,129 | 393,129 − 0 − 0 |

The export is a single query, not a concatenation of chunks, so it contains no exact duplicate by construction. The JSON file was not merged into it: it starts on 1 December 2026, one day after the period ends. The 195 extra rows are **not** exact copies: they share an origin second and a place name but differ in epicentre, magnitude or identifier, so they are near-duplicates and stay in the raw data.

## 4. Data card

| Field | Value |
|---|---|
| Name | AFAD earthquake catalogue, Türkiye and the surrounding 50 km buffer, 2015–2026 |
| Source and attribution | AFAD event catalogue, <https://deprem.afad.gov.tr/event-catalog>; public web service in Appendix B. No explicit reuse licence: the catalogue is public and is cited here and under every figure |
| Method | manual download of the catalogue export (2015–2026) plus automated requests to the web service (current window, `scripts/collect_afad.py`) |
| Scope | 1 Jan 2015 – 30 Nov 2026, box 35.5–42.5 °N / 25.2–45.2 °E, no magnitude filter (Mc later); includes events in Greece, Bulgaria, Georgia, Armenia, Iran, Iraq, Syria and the Aegean and Mediterranean |
| Unit of observation | one row = one seismic event as reported by AFAD |
| Size and storage | 393,129 rows × 9 columns, 34.6 MiB; both files unchanged, sha256 in `logs/manifest.csv` |
| Columns | `Date`, `Longitude`, `Latitude`, `Depth`, `Rms`, `Type`, `Magnitude`, `Location`, `EventID`; Appendix A gives the measurement scale of each and its pandas dtype |
| Time zone | UTC; Turkish local time = UTC + 3 h |
| Magnitude types | ML 387,407 (98.54 %), Mw 3,317 (0.84 %), MW 2,218 (0.56 %), Md 187 (0.05 %); exactly one magnitude per event |
| Missing values | only `Location` is empty, in 20 rows (0.005 %); every other column is complete. The check scans each column as text for placeholders (`-`, `N/A`, `unknown`, `null`, `?`), not only for `NaN` |
| Personal data and licence | none: only geophysical measurements and place names; course project only, not redistributed outside the course |
| Fit for use | hazard-monitoring catalogue, not a research product; automatic location, revised event by event; missing group: events below the detection threshold; no uncertainty or station data |
| Known limitations | mixed magnitude types (`Mw` / `MW`); 38.87 % of depths fixed at exactly 7.0 km; 142 zero or negative depths; 91 zero residuals; 195 suspected near-duplicates; short-term incompleteness after the 2023 mainshocks; the bounding box includes neighbouring countries (Section 6) |

## 5. What was collected?

![Figure 1. Earthquakes per month in the AFAD catalogue, 2015–2026. The three labelled sequences are the Elazığ (Sivrice) earthquake of 24 January 2020, the Samos–İzmir earthquake of 30 October 2020 and the Kahramanmaraş earthquakes of 6 February 2023. Source: AFAD.](figures/fig1_events_per_month.png){width=82%}

The catalogue contains 143 complete months. June 2019 is the quietest with 1,188 events and February 2023 the busiest with 14,197, twelve times more.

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

![Figure 2. Magnitude distribution of the raw catalogue, log scale, before any magnitude of completeness is applied. Source: AFAD.](figures/fig2_magnitude_histogram.png){width=56%}

Magnitudes range from 0.0 to 7.7 with a median of 1.6. Three quarters of the rows (74.0 %) are below M 2.0, 2,367 events reach M 4.0 and 183 reach M 5.0.

![Figure 3. Raw epicentres inside the bounding box. No country filter is applied at this stage. Source: AFAD.](figures/fig3_epicentre_map.png){width=62%}

| Benchmark event | Expected (UTC) | Expected M | Found | AFAD time (UTC) | AFAD time (local) | AFAD M | Type |
|---|---|---|---|---|---|---|---|
| Elazığ (Sivrice) | 24 Jan 2020, 17:55 | 6.8 | yes | 17:55:11 | 20:55:11 | 6.8 | Mw |
| Samos–İzmir | 30 Oct 2020, 11:51 | 6.6–7.0 | yes | 11:51:23 | 14:51:23 | 6.6 | Mw |
| Pazarcık (Kahramanmaraş) | 6 Feb 2023, 01:17 | 7.7 | yes | 01:17:32 | 04:17:32 | 7.7 | MW |
| Elbistan (Kahramanmaraş) | 6 Feb 2023, 10:24 | 7.6 | yes | 10:24:47 | 13:24:47 | 7.6 | MW |

All four benchmark events are present, within a minute in time and 0.1 in magnitude. The 2023 year alone holds 73,947 events (18.81 %) and February–April 2023 hold 37,273 (9.5 %); the 2025 count (53,167) is the second highest, but whether that is activity or network sensitivity is left to preprocessing. The catalogue records what AFAD reported, not what the ground did.

## 6. Known data-quality issues (not fixed yet)

Each issue is measured on the raw rows and illustrated with real values. Every one goes into the preprocessing log with a decision.

| Column | Issue | Rows | Examples |
|---|---|---|---|
| `Depth` | exactly 7.0 km (38.87 %), and 61.35 % within ±0.1 km of it | 152,799 / 241,221 | `Ege Denizi`, `Aladağ (Adana)`, `Sincik (Adıyaman)` |
| `Depth` | exactly 5.0 km or 10.0 km, other default-looking values | 143 / 148 | `Marmara Denizi`, `Hani (Diyarbakır)` |
| `Depth` | zero or negative (impossible) / above 100 km | 142 / 157 | min −0.034 km, max 191.3 km |
| `Rms` | 0 s (no residual reported) / above 10 s (poor location) | 91 / 12 | max 82.8 s |
| `Magnitude` | exactly 0.0, a floor value | 5 | 0.0 |
| `Magnitude` / `Type` | mixed types and inconsistent spelling | all rows | ML, Mw, **MW** (2,218), Md |
| `EventID` | duplicate identifiers | 0 | — |
| `EventID` | same second and place name, different ID (near-duplicate) | 195 extra rows, 192 groups | 132 groups also differ in magnitude |
| `Location` | empty place name | 20 | — |
| `Date` | day-first `dd.mm.yyyy HH:MM:SS`, UTC | all 393,129 | `06.02.2023 01:17:32` |
| `Latitude` / `Longitude` | events in neighbouring countries inside the box | ≈ 6,950 | İran 2,224 · Irak 1,116 · Suriye 1,250 · Gürcistan 1,431 · Ermenistan 619 · Bulgaristan 262 · Yunanistan 50 |
| `Magnitude` | dip in small events right after the 2023 mainshocks | see below | 17 events below M 2 on 6 Feb against 51–58 per day before |

The depth issue is the most serious: the median is exactly 7.0 km and the interquartile range 7.00–7.12 km, so more than three fifths of the catalogue carries a value that cannot be a free measurement. Another 142 rows report a depth of zero or below and 157 over 100 km; those are impossible or implausible in the box and will be set to missing, not guessed. For `Rms`, 91 rows report 0.00 s and 12 more than 10 s, so the location quality is untrustworthy in both tails.

Duplicates are not always exact copies, as the course warns. In 192 groups (387 rows, 195 beyond the first) records share the origin second and place name but differ in epicentre, magnitude or identifier: all 192 differ in coordinates and 132 in magnitude, which points to a re-location rather than two events, and an identifier check finds none of them. They stay in the raw data and will be resolved in preprocessing with a documented rule. The mixed magnitudes and the dip in small events after 6 February 2023 (51 events below M 2 on 5 February, 17 on 6 February while the total jumps to 576) are recording effects, not physical absences, and will constrain the Omori–Utsu window.

## 7. Lessons learned

- **Check the service contract before planning the extraction.** The proposal assumed eleven years of history in monthly chunks. One test request showed the October 2026 cap of 1,000 events; finding it after 143 requests would have cost the milestone.
- **Verify the time zone on a known event, not on the first row.** The Pazarcık event at 01:17 UTC (04:17 local) is an unambiguous marker, and documentation, API and export agree on UTC.
- **Profile the format before loading.** The export uses `dd.mm.yyyy HH:MM:SS`, UTF-8 with a BOM, a decimal point and two spellings of Mw; a default date parser loses the first row, so the parser and the encoding are explicit.
- **Check every column, and match duplicates the way the data was produced.** A first count found 0 missing values because it looked at magnitude and depth; a text-level scan found 20 empty `Location` entries. Matching on identifier and exact epicentre found nothing; matching on the origin second and place name found 195 near-duplicates.
- **Treat depth as a reported field, not a measured one.** Almost two thirds of the values sit within 0.1 km of 7 km. Preprocessing must decide how to use them, and the analysis report must say so.

## 8. Files of this milestone

| File | Content |
|---|---|
| `data/raw/afad_manual/data.csv` | raw catalogue export, unchanged (393,129 rows); `data.xlsx` is the same export, git-ignored |
| `data/raw/afad/afad_2026-12.json` | raw web-service response, 1–11 Dec 2026 |
| `logs/manifest.csv`, `logs/api_check.md` | sha256 of every file; parameters, fields, time zone and cap of the service |
| `scripts/collect_afad.py`, `scripts/import_afad_manual.py` | collection code (chunks, pauses, retries, splitting, resume) and export registration |
| `notebooks/first_look.ipynb` | reproduces every number, table and figure of this report |
| `reports/AIEN4101_Earthquakes_Data_Collection_Report.docx` | this report |
| `reports/tables/*.csv`, `summary.json` | every number used here, exported by the notebook |

## Appendix A. Fields of the raw data

| # | Field | Type and scale | Unit | Description | Example |
|---|---|---|---|---|---|
| 1 | `Date` | timestamp · interval · continuous | UTC | origin time of the event | `06.02.2023 01:17:32` |
| 2 | `Longitude` | decimal · interval · continuous | degrees east | epicentre longitude | `37.27728` |
| 3 | `Latitude` | decimal · interval · continuous | degrees north | epicentre latitude | `37.03996` |
| 4 | `Depth` | decimal · ratio · continuous | km | focal depth as reported by AFAD | `8.60` |
| 5 | `Rms` | decimal · ratio · continuous | s | root-mean-square residual of the location | `1.92` |
| 6 | `Type` | text · nominal · discrete | — | magnitude type | `MW` |
| 7 | `Magnitude` | decimal · interval, log scale · continuous | — | magnitude value | `7.7` |
| 8 | `Location` | text · nominal · discrete | — | nearest settlement or region, as reported | `Pazarcık (Kahramanmaraş)` |
| 9 | `EventID` | integer identifier · nominal · discrete | — | AFAD event identifier, unique in the export | `543428` |

Course scales: nominal data only labels (`Type`, `Location`); interval data has equal steps but no meaningful ratio (`Date`, coordinates, magnitude on its log scale); ratio data has a true zero (`Depth`, `Rms`). `EventID` is an identifier, read as **text** and never averaged, the rule that also keeps plate codes and postcodes as text.

The JSON response of the web service carries the same information plus `country`, `province`, `district`, `neighborhood`, `isEventUpdate` and `lastUpdateDate`. These fields exist only in the API file, not in the catalogue export, which is why they are not part of the project dataset.

## Appendix B. Exact API request

One complete example, for the test window of the Pazarcık mainshock:

```
https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter
  ?start=2023-02-06T00:00:00
  &end=2023-02-06T02:00:00
  &minlat=35.5&maxlat=42.5&minlon=25.2&maxlon=45.2
  &format=json
```

| Parameter | Value | Meaning |
|---|---|---|
| `start`, `end` | `YYYY-MM-DDThh:mm:ss` | origin-time window, UTC |
| `minlat`, `maxlat` | 35.5, 42.5 | latitude bounds |
| `minlon`, `maxlon` | 25.2, 45.2 | longitude bounds |
| `format` | `json` | response format (`json`, `xml`, `csv`, `kml`, `geojson`) |
| `limit` | implicit 1,000 | maximum rows per call (1–1000) |
| `offset` | not used | the service keeps only 1,000 events in total |

A `User-Agent` identifying the team is sent with every request, every call has a timeout, requests are spaced by 2.5 s, and the service is queried only from the public endpoint. The service requires no key, so no credential is stored in the repository or in the notebook.

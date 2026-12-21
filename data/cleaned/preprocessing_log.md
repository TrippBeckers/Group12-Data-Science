# Preprocessing log: Earthquakes in Türkiye (Group 12, AIEN4101 Fall 2026)

Step-by-step record of how `data/raw/earthquake_rawData.csv` (AFAD export of 6 Dec 2026) was turned into `data/cleaned/earthquake_cleaned.csv`. Every number below is computed by `preprocessing.ipynb`; the step names match the cell headings in that notebook. The raw file is never changed.

## Summary

* 370,740 raw rows → 358,305 cleaned rows; 12,435 removed (3.4%), in two steps only (S5 and S13).
* 9 raw columns → 29 cleaned columns: 6 unchanged, 3 replaced (Date → time_utc, Depth → depth_km, Type → mag_type), 20 added.
* Completeness: Mc = 1.6 for all of Türkiye (ML, Maximum Curvature + 0.2); conservative global Mc = 1.7.
* Gardner–Knopoff: 25 independent mainshocks (M ≥ 5.5), 21 usable for RQ2; 139,582 events labelled post-mainshock.

## Log entries

### 1. S1 Check the raw file

* **Found:** 370,740 rows × 9 columns (Date, Longitude, Latitude, Depth, Rms, Type, Magnitude, Location, EventID); 0 missing values in any column.
* **Done:** Nothing changed. The raw file is read into memory; all changes are made on a copy and saved to data/cleaned/.
* **Why:** The raw export must stay identical to the file described in the data collection report.
* **Affected:** 0 rows, 0 values.
* **Notebook:** Section 1 and Section 2, Step 1

### 2. S2 Parse timestamps

* **Found:** Date is text 'DD.MM.YYYY HH:MM:SS' in UTC, newest event first; 0 values cannot be parsed. 11,258 events fall in periods when Türkiye time was UTC+2 (winters before Sep 2016).
* **Done:** Parsed Date with an explicit format into time_utc (timezone-aware UTC) and derived time_local with the Europe/Istanbul rules. The original Date text is dropped from the cleaned file (time_utc holds the same value).
* **Why:** All time windows (rates, Omori, Gardner–Knopoff) need real timestamps; an explicit format avoids month/day swaps; the proposal stores UTC and derives local time, and the real offset history avoids a 1 h error.
* **Affected:** 370,740 of 370,740 values parsed; 2 columns added; 11,258 local times use UTC+2.
* **Notebook:** Section 2, Step 2

### 3. S3 Duplicates

* **Found:** 0 duplicate EventIDs; 0 rows with the same Date + Latitude + Longitude. The export has no 'event updated' columns.
* **Done:** Checked both keys and kept the first row of any duplicate (none found). No version handling possible.
* **Why:** A duplicated event would be counted twice in rates and b-values.
* **Affected:** 0 rows removed; 370,740 rows remain.
* **Notebook:** Section 2, Step 3

### 4. S4 Magnitude types

* **Found:** Labels {'ML': 365302, 'Mw': 3391, 'MW': 1967, 'Md': 80}. 'Mw' and 'MW' are the same scale in two spellings. Among M ≥ 5.5 events: {'Mw': 38, 'ML': 5}.
* **Done:** Renamed MW to Mw (column mag_type). No conversion between ML, Mw and Md. Mc and b-values will use ML only; the M ≥ 5.5 mainshock threshold uses the reported magnitude.
* **Why:** Two spellings would split one scale in every count. ML is the only scale present at all magnitudes and years; converting with an ML–Mw relation would add model error to the 1.5 % of events that are not ML.
* **Affected:** 1,967 values relabelled; result {'ML': 365302, 'Mw': 5358, 'Md': 80}.
* **Notebook:** Section 3, Step 4

### 5. S5 Zero magnitudes

* **Found:** 3 events with Magnitude = 0.0 (Köyceğiz (Muğla), Çiçekdağı (Kırşehir), Çamoluk (Giresun)).
* **Done:** Removed these rows.
* **Why:** M 0.0 is a placeholder, not a measured size, and lies far below any completeness magnitude, so these rows could never enter an analysis.
* **Affected:** 3 rows removed; 370,737 rows remain.
* **Notebook:** Section 3, Step 5

### 6. S6 Zero and negative depths

* **Found:** 97 events with Depth ≤ 0 km (values: {0.0: 95, -0.014: 2}).
* **Done:** Set these depths to missing (NaN) in depth_km. The rows are kept.
* **Why:** A focal depth at or above the surface is not a measurement. The event itself (time, place, magnitude) is valid and is still needed for rates, Mc and aftershock counts; only depth statistics must skip it. This follows the plan in the collection report (Section 3).
* **Affected:** 97 values set to missing; 0 rows removed.
* **Notebook:** Section 4, Step 6

### 7. S7 Very deep events

* **Found:** 174 events deeper than 100 km (max 262.5 km); 63% are offshore (Aegean and Mediterranean, where the African plate subducts).
* **Done:** Kept and flagged depth_gt_100km.
* **Why:** Intermediate-depth events under the Hellenic and Cyprus arcs are physically plausible; removing them would change the depth distribution of the Aegean and Mediterranean regions.
* **Affected:** 0 rows removed; 174 rows flagged.
* **Notebook:** Section 4, Step 7

### 8. S8 Fixed default depth

* **Found:** 141,927 events (38.3%) at exactly 7.0 km; 225,802 (60.9%) between 6.9 and 7.1 km; only 132 at exactly 5.0 km and 143 at 10.0 km.
* **Done:** Kept and flagged depth_fixed (exactly 7.0 km). The depth value is not changed.
* **Why:** 7.0 km is AFAD's default when depth is not resolved, so these depths carry no information; dropping the events would remove 38 % of the catalogue and bias rates. RQ1 depth statistics are reported with and without flagged events, and depth is a weak RQ3 feature (collection report, Section 6).
* **Affected:** 0 rows removed; 141,927 rows flagged.
* **Notebook:** Section 4, Step 8

### 9. S9 RMS location quality

* **Found:** 82 events with RMS = 0 s and 124 with RMS > 2 s (max 78.48 s); median RMS 0.38 s.
* **Done:** Kept and flagged rms_flag. No rows removed.
* **Why:** RMS describes how well the location fits the arrival times. RMS = 0 usually means too few stations; very large RMS means a poor location. Together they are 0.06 % of events, too few to change any distribution, and a poorly located event still counts in daily rates. Spatial results can exclude them.
* **Affected:** 0 rows removed; 206 rows flagged.
* **Notebook:** Section 4, Step 9

### 10. S10 Split the location text

* **Found:** Location holds several facts in one string. 72,878 sea events, 5,008 lake/dam events, 77,688 with a distance to the nearest settlement, 127 rows with only a sea name (no district or province).
* **Done:** Split with a regular expression into water_body, distance_km, district and province (9 island rows in a second format 'Sea, Island (Greek name), District (Province)' handled separately); added is_offshore (Aegean, Mediterranean, Marmara or Black Sea) and in_lake_or_dam. Location text is kept unchanged.
* **Why:** Province is needed for the region mapping, distance for the 50 km coastal buffer, and the offshore flag is required by the proposal. Lakes and dams lie inside Türkiye and are not offshore.
* **Affected:** 4 columns parsed for 370,610 rows; 127 rows without province (Step 11).
* **Notebook:** Section 5, Step 10

### 11. S11 Rows without a province

* **Found:** 127 rows name only a sea ({'Marmara Denizi': 112, 'Ege Denizi': 12, 'Akdeniz': 2, 'Karadeniz': 1}). Their nearest located neighbour is 0.2 km away (median; max 12.7 km).
* **Done:** Took province and district from the nearest event with a province; estimated distance_km as the neighbour's distance plus the separation; flagged province_from_coords; marked them offshore.
* **Why:** Dropping them would remove real events in the Marmara Sea, where the 2025 Silivri sequence is. Coordinates are reliable, so the nearest neighbour gives the same coastal province a map would.
* **Affected:** 127 rows filled (Aydın: 1, Balıkesir: 3, Bursa: 1, Muğla: 3, Tekirdağ: 12, Yalova: 6, Çanakkale: 4, İstanbul: 91, İzmir: 6); 0 rows removed.
* **Notebook:** Section 5, Step 11

### 12. S12 Seven geographical regions

* **Found:** 81 distinct provinces, all spelled as in the official list; 0 provinces unmapped.
* **Done:** Added region from a fixed province → region table (81 provinces, 7 regions). Offshore events take the region of the province of their nearest settlement.
* **Why:** RQ1 compares the seven regions. A province lookup uses AFAD's own place assignment and needs no external boundary file (see Step 13 for how this differs from the polygon in the proposal).
* **Affected:** region filled for all rows: Aegean 122,323, Eastern Anatolia 72,512, Mediterranean 60,994, Marmara 60,795, Central Anatolia 22,917, Southeastern Anatolia 19,284, Black Sea 11,912.
* **Notebook:** Section 5, Step 12

### 13. S13 50 km coastal buffer

* **Found:** 12,432 offshore events more than 50 km from the nearest settlement (Akdeniz 6,185, Ege Denizi 6,085, Karadeniz 162): 12,428 with AFAD's own distance, as counted in the collection report, and 4 with the distance estimated in Step 11; 5 of them with M ≥ 5.5. Most affected regions: Aegean 7.4%, Mediterranean 4.2%, Black Sea 1.1%.
* **Done:** Removed rows with distance_km > 50.
* **Why:** They lie outside the study area defined in the proposal (land + 50 km offshore): mostly the southern Aegean and the Hellenic and Cyprus arcs, far from any Turkish region. Effect: the Aegean region loses 7.4% of its events and 10.8% of all M ≥ 3 events go, so regional results describe nearshore activity only.
* **Affected:** 12,432 rows removed; 358,305 rows remain.
* **Notebook:** Section 5, Step 13

### 14. S14 Completeness magnitude

* **Found:** Peak of the ML distribution gives Mc = 1.6 for all of Türkiye; regional Mc 1.4–1.7, yearly Mc 1.4–1.7. GFT90 agrees with MAXC + 0.2 within 0.2 for 13 of 20 units; it is higher for none and lower for ['Black Sea', 'Eastern Anatolia', 'Southeastern Anatolia', 2015, 2016, 2020, 2024]. The stricter GFT95 is much higher for ['Mediterranean', 'Southeastern Anatolia', '2020', '2021', '2023'], the regions and years of the largest sequences, a sign of short-term incompleteness after large mainshocks.
* **Done:** Saved all estimates to mc_estimates.csv. Added mc_region and above_mc_region (regional Mc), and above_mc_global with the conservative Mc = 1.7 (highest regional or yearly MAXC + 0.2 or GFT90 estimate). No rows removed. GFT95 is reported but not used as a threshold.
* **Why:** Rates and b-values are only valid above Mc. The proposal uses regional Mc for RQ1 and a conservative global Mc for all rate comparisons (RQ2, RQ3), so changes in the station network over time or region cannot create artificial differences. Rows below Mc stay in the file because the labels in Step 15 need the full catalogue. Incompleteness in the first days after a large mainshock is not solved by one threshold; as planned in the proposal's risk table, RQ2 uses a sequence-specific Mc for the first days and reports how Omori fits change.
* **Affected:** 0 rows removed; 153,008 rows (42.7%) at or above Mc 1.7; 196,504 at or above their regional Mc.
* **Notebook:** Section 6, Step 14

### 15. S15 Gardner–Knopoff mainshocks and labels

* **Found:** 38 events with M ≥ 5.5 in the study area: 25 independent mainshocks, 13 inside the window of a larger earlier event (sequence members). 23,356 events fall inside two or more windows; 4 windows run past 30 Nov 2026.
* **Done:** Added is_mainshock, post_mainshock (RQ3 target), mainshock_id, ms_distance_km and ms_elapsed_days; overlaps assigned by the smallest normalised space–time distance. Saved the mainshock catalogue to mainshocks.csv.
* **Why:** Implements the labelling rules of the proposal exactly. Doing it once in preprocessing gives RQ2 and RQ3 the same sequences. Limitation: mainshocks before 2015 are not in the export, so events in early 2015 that belong to an older sequence (e.g. the May 2014 North Aegean Mw 6.9, whose window lasts until late 2016) are labelled background.
* **Affected:** 0 rows removed; 139,582 rows (39.0%) labelled post_mainshock = 1; 63,989 of them at or above Mc 1.7.
* **Notebook:** Section 7, Step 15

### 16. S16 Isolated mainshocks (RQ2)

* **Found:** Of 25 independent mainshocks, 24 are isolated; not isolated: ['Elbistan (Kahramanmaraş)']. 3 more are isolated by the proposal's rule but lie so close to a larger, earlier mainshock that their counting circle overlaps its active window (Doğanşehir (Malatya), Yeşilyurt (Malatya), Kozan (Adana)). 0 lack the 30-day pre-window and 0 lack days 31–90.
* **Done:** Added isolated (proposal rule), overlaps_larger_window, has_pre_window, has_days_31_90 and rq2_usable (all four conditions) to mainshocks.csv.
* **Why:** The pre-mainshock baseline must not contain another sequence, and each paired test needs all three periods. The overlap check is an addition to the proposal: without it, the post-mainshock counts of a M 5.6 event about 100 km from the 2023 Pazarcık M 7.7 would mostly be Pazarcık aftershocks.
* **Affected:** 21 mainshocks usable for RQ2; 0 rows of the event table changed.
* **Notebook:** Section 7, Step 16

### 17. S17 Save

* **Found:** 358,305 rows × 29 columns after Steps 1–16. Raw columns replaced: ['Date', 'Depth', 'Type'] (Date → time_utc, Depth → depth_km, Type → mag_type).
* **Done:** Sorted by time (oldest first), fixed the column order, saved earthquake_cleaned.csv (UTF-8) and the same table as earthquake_cleaned.parquet; column dictionary written into the log.
* **Why:** One analysis-ready file with all flags; Parquet keeps the types and loads much faster, as the collection report asked for the 370,000-row catalogue.
* **Affected:** 358,305 rows written; 0 rows removed.
* **Notebook:** Section 8, Step 17

## Who or what is no longer represented?

Rows removed per region (region before removal; S5 rows are spread over three provinces):

| region                |   events before |   removed | share   |
|:----------------------|----------------:|----------:|:--------|
| Aegean                |          122323 |      9043 | 7.4%    |
| Mediterranean         |           60994 |      2565 | 4.2%    |
| Marmara               |           60795 |       698 | 1.1%    |
| Black Sea             |           11912 |       126 | 1.1%    |
| Central Anatolia      |           22917 |         0 | 0.0%    |
| Eastern Anatolia      |           72512 |         0 | 0.0%    |
| Southeastern Anatolia |           19284 |         0 | 0.0%    |

M ≥ 5.5 events removed by the buffer: 5 (13.05.2025 22:51:17 M6.0 Akdeniz - [159.91 km] Datça (Muğla); 26.12.2021 18:59:08 M5.5 Akdeniz - [177.06 km] Datça (Muğla); 19.10.2021 05:32:35 M6.0 Akdeniz - [194.43 km] Kaş (Antalya); 30.01.2020 11:21:34 M5.5 Akdeniz - [171.80 km] Marmaris (Muğla); 16.04.2015 18:07:37 M5.9 Akdeniz - [213.23 km] Datça (Muğla)).
Regional results therefore describe land and nearshore seismicity; the Hellenic and Cyprus arcs are out of scope.

## Completeness estimates (ML only)

| unit                  |   n_ML |   Mc_maxc |   Mc_gft90 |   Mc_gft95 | group   |
|:----------------------|-------:|----------:|-----------:|-----------:|:--------|
| Türkiye               | 353677 |       1.6 |        1.4 |      nan   | all     |
| Aegean                | 111928 |       1.5 |        1.3 |      nan   | region  |
| Black Sea             |  11629 |       1.4 |        1.1 |        1.5 | region  |
| Central Anatolia      |  22688 |       1.4 |        1.3 |        1.5 | region  |
| Eastern Anatolia      |  71485 |       1.6 |        1.3 |      nan   | region  |
| Marmara               |  59486 |       1.5 |        1.3 |        1.6 | region  |
| Mediterranean         |  57432 |       1.7 |        1.6 |        3   | region  |
| Southeastern Anatolia |  19029 |       1.7 |        1.4 |        2   | region  |
| 2015                  |  17342 |       1.7 |        1.4 |      nan   | year    |
| 2016                  |  15668 |       1.7 |        1.4 |      nan   | year    |
| 2017                  |  33152 |       1.7 |        1.5 |      nan   | year    |
| 2018                  |  18449 |       1.5 |        1.3 |      nan   | year    |
| 2019                  |  19808 |       1.5 |        1.3 |      nan   | year    |
| 2020                  |  29114 |       1.7 |        1.4 |        2.9 | year    |
| 2021                  |  19930 |       1.7 |        1.5 |        2.8 | year    |
| 2022                  |  18237 |       1.5 |        1.3 |      nan   | year    |
| 2023                  |  70824 |       1.7 |        1.5 |        3   | year    |
| 2024                  |  29863 |       1.6 |        1.3 |        1.5 | year    |
| 2025                  |  49481 |       1.4 |        1.2 |        1.4 | year    |
| 2026                  |  31809 |       1.4 |        1.2 |        1.4 | year    |

## Mainshock catalogue (Gardner–Knopoff)

| time_utc         |   Magnitude | mag_type   | Location                                       |   L_km |   T_days |   n_post_events | isolated   | overlaps_larger_window   | rq2_usable   | window_censored   |
|:-----------------|------------:|:-----------|:-----------------------------------------------|-------:|---------:|----------------:|:-----------|:-------------------------|:-------------|:------------------|
| 2017-03-02 11:07 |         5.5 | Mw         | Samsat (Adıyaman)                              |   46.1 |    267.9 |            1350 | True       | False                    | True         | False             |
| 2017-06-12 12:28 |         6.2 | Mw         | Ege Denizi - [22.36 km] Karaburun (İzmir)      |   56.3 |    640.6 |            4670 | True       | False                    | True         | False             |
| 2017-07-20 22:31 |         6.5 | Mw         | Ege Denizi - [12.00 km] Bodrum (Muğla)         |   61.3 |    884.9 |            9767 | True       | False                    | True         | False             |
| 2019-03-20 06:34 |         5.5 | Mw         | Acıpayam (Denizli)                             |   46.1 |    267.9 |            2627 | True       | False                    | True         | False             |
| 2019-08-08 11:25 |         6   | Mw         | Bozkurt (Denizli)                              |   53.2 |    499.3 |            1866 | True       | False                    | True         | False             |
| 2019-09-26 10:59 |         5.8 | Mw         | Marmara Denizi - [21.07 km] Silivri (İstanbul) |   50.2 |    389.2 |             612 | True       | False                    | True         | False             |
| 2020-01-24 17:55 |         6.8 | Mw         | Sivrice (Elazığ)                               |   66.8 |    904.7 |            7708 | True       | False                    | True         | False             |
| 2020-06-14 14:24 |         5.7 | Mw         | Karlıova (Bingöl)                              |   48.8 |    343.7 |             560 | True       | False                    | True         | False             |
| 2020-06-26 07:21 |         5.5 | Mw         | Saruhanlı (Manisa)                             |   46.1 |    267.9 |             639 | True       | False                    | True         | False             |
| 2020-10-30 11:51 |         6.6 | Mw         | Ege Denizi - [27.20 km] Seferihisar (İzmir)    |   63.1 |    891.5 |           10213 | True       | False                    | True         | False             |
| 2021-08-01 04:31 |         5.5 | Mw         | Ege Denizi - [47.57 km] Datça (Muğla)          |   46.1 |    267.9 |            1945 | True       | False                    | True         | False             |
| 2022-11-23 01:08 |         5.9 | Mw         | Gölyaka (Düzce)                                |   51.7 |    440.9 |            1015 | True       | False                    | True         | False             |
| 2023-02-06 01:17 |         7.7 | Mw         | Pazarcık (Kahramanmaraş)                       |   86.3 |    966.7 |           13572 | True       | False                    | True         | False             |
| 2023-02-06 02:03 |         5.6 | Mw         | Doğanşehir (Malatya)                           |   47.5 |    303.4 |            3090 | True       | True                     | False        | False             |
| 2023-02-06 10:24 |         7.6 | Mw         | Elbistan (Kahramanmaraş)                       |   83.9 |    959.6 |           24851 | False      | True                     | False        | False             |
| 2023-02-06 10:26 |         5.8 | ML         | Yeşilyurt (Malatya)                            |   50.2 |    389.2 |           13845 | True       | True                     | False        | False             |
| 2023-02-20 17:04 |         6.4 | Mw         | Yayladağı (Hatay)                              |   59.6 |    821.8 |            2485 | True       | False                    | True         | False             |
| 2023-07-25 05:44 |         5.5 | Mw         | Kozan (Adana)                                  |   46.1 |    267.9 |            1904 | True       | True                     | False        | False             |
| 2024-04-18 15:11 |         5.6 | Mw         | Sulusaray (Tokat)                              |   47.5 |    303.4 |             468 | True       | False                    | True         | False             |
| 2024-10-16 07:46 |         5.9 | Mw         | Kale (Malatya)                                 |   51.7 |    440.9 |            4289 | True       | False                    | True         | False             |
| 2025-04-23 09:49 |         6.2 | Mw         | Marmara Denizi - [24.05 km] Silivri (İstanbul) |   56.3 |    640.6 |            1351 | True       | False                    | True         | True              |
| 2025-06-02 23:17 |         5.8 | Mw         | Akdeniz - [10.43 km] Marmaris (Muğla)          |   50.2 |    389.2 |             373 | True       | False                    | True         | False             |
| 2025-08-10 16:53 |         6.1 | Mw         | Sındırgı (Balıkesir)                           |   54.7 |    565.6 |           28416 | True       | False                    | True         | True              |
| 2026-03-13 00:35 |         5.5 | Mw         | Niksar (Tokat)                                 |   46.1 |    267.9 |             216 | True       | False                    | True         | True              |
| 2026-05-20 06:00 |         5.6 | Mw         | Battalgazi (Malatya)                           |   47.5 |    303.4 |            1750 | True       | False                    | True         | True              |

## Cleaned columns

| column               | meaning                                                              |
|:---------------------|:---------------------------------------------------------------------|
| EventID              | AFAD event identifier (unique)                                       |
| time_utc             | origin time, UTC (ISO 8601)                                          |
| time_local           | origin time in Türkiye local time (Europe/Istanbul rules)            |
| Latitude             | epicentre latitude, °N                                               |
| Longitude            | epicentre longitude, °E                                              |
| depth_km             | focal depth in km; missing where AFAD reported ≤ 0 km (S6)           |
| Magnitude            | reported magnitude                                                   |
| mag_type             | magnitude type ML, Mw or Md (MW merged into Mw, S4)                  |
| Rms                  | RMS travel-time residual of the location, s                          |
| Location             | AFAD location text, unchanged                                        |
| water_body           | sea, lake or dam name; missing on land                               |
| distance_km          | distance to the nearest settlement for water events; missing on land |
| district             | nearest district                                                     |
| province             | province of the nearest district                                     |
| region               | one of Türkiye's seven geographical regions (S12)                    |
| is_offshore          | event in the Aegean, Mediterranean, Marmara or Black Sea             |
| in_lake_or_dam       | event in a lake or dam lake                                          |
| province_from_coords | province taken from the nearest located event (S11)                  |
| depth_fixed          | depth is AFAD's fixed default of exactly 7.0 km (S8)                 |
| depth_gt_100km       | depth deeper than 100 km (S7)                                        |
| rms_flag             | RMS = 0 or RMS > 2 s (S9)                                            |
| mc_region            | completeness magnitude of the event's region (S14)                   |
| above_mc_region      | Magnitude ≥ regional Mc                                              |
| above_mc_global      | Magnitude ≥ conservative global Mc (1.7)                             |
| is_mainshock         | independent Gardner–Knopoff mainshock (M ≥ 5.5)                      |
| post_mainshock       | RQ3 target: 1 inside a mainshock's Gardner–Knopoff window (S15)      |
| mainshock_id         | EventID of the mainshock the event is assigned to                    |
| ms_distance_km       | distance to that mainshock (defines the label: never an RQ3 feature) |
| ms_elapsed_days      | days since that mainshock (defines the label: never an RQ3 feature)  |

## Before / after

|                              |   before (raw) |   after (cleaned) |
|:-----------------------------|---------------:|------------------:|
| rows                         |         370740 |            358305 |
| columns                      |              9 |                29 |
| missing values (all columns) |              0 |           1242036 |

| reason                           |   rows removed |
|:---------------------------------|---------------:|
| S13 outside 50 km coastal buffer |          12432 |
| S5 magnitude = 0                 |              3 |
| total                            |          12435 |

Missing values per column:

| column (raw → cleaned)     | missing before   |   missing after | reason for missing after                     |
|:---------------------------|:-----------------|----------------:|:---------------------------------------------|
| Date → time_utc            | 0                |               0 |                                              |
| Longitude                  | 0                |               0 |                                              |
| Latitude                   | 0                |               0 |                                              |
| Depth → depth_km           | 0                |              94 | S6: depths ≤ 0 km set to missing             |
| Rms                        | 0                |               0 |                                              |
| Type → mag_type            | 0                |               0 |                                              |
| Magnitude                  | 0                |               0 |                                              |
| Location                   | 0                |               0 |                                              |
| EventID                    | 0                |               0 |                                              |
| time_local (new)           | –                |               0 |                                              |
| water_body (new)           | –                |          292851 | land events (no water body)                  |
| distance_km (new)          | –                |          292922 | land events (AFAD gives no distance on land) |
| district (new)             | –                |               0 |                                              |
| province (new)             | –                |               0 |                                              |
| region (new)               | –                |               0 |                                              |
| is_offshore (new)          | –                |               0 |                                              |
| in_lake_or_dam (new)       | –                |               0 |                                              |
| province_from_coords (new) | –                |               0 |                                              |
| depth_fixed (new)          | –                |               0 |                                              |
| depth_gt_100km (new)       | –                |               0 |                                              |
| rms_flag (new)             | –                |               0 |                                              |
| mc_region (new)            | –                |               0 |                                              |
| above_mc_region (new)      | –                |               0 |                                              |
| above_mc_global (new)      | –                |               0 |                                              |
| is_mainshock (new)         | –                |               0 |                                              |
| post_mainshock (new)       | –                |               0 |                                              |
| mainshock_id (new)         | –                |          218723 | events outside every Gardner–Knopoff window  |
| ms_distance_km (new)       | –                |          218723 | events outside every Gardner–Knopoff window  |
| ms_elapsed_days (new)      | –                |          218723 | events outside every Gardner–Knopoff window  |

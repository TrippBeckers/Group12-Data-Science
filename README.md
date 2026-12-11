# Group12-Data-Sience
This is the Repo for group 12 in the course Introduction to Data Sience at Isik Universitie
![Bro where C](Bro%20no%20C.png)

## Part 1 - Data Collection

`data/earthquakes.csv` is a merged earthquake catalog for the Turkey region
(latitude 35.8–42.2, longitude 25.6–44.8), currently about 176,000 events from
1970 to today. It is built and refreshed by `fetch_earthquakes.py`.

### API endpoints used

| Source | Endpoint | What it provides |
|--------|----------|------------------|
| AFAD | `https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter` | The latest 1,000 events, all magnitudes (about M0.4+). Re-downloaded on every run and merged by event ID. |
| USGS | `https://earthquake.usgs.gov/fdsnws/event/1/query` | History since 1970 with magnitude ≥ 3.0. Downloaded once. |
| EMSC | `https://www.seismicportal.eu/fdsnws/event/1/query` | History since 2000 with magnitude 2.0–2.99. Downloaded once. |

The three sources cover different ranges on purpose: AFAD has the freshest and
smallest events, EMSC fills the M2–M3 history, and USGS fills the older M3+
history. Together they avoid duplicates by time/magnitude split.

Notes:

- AFAD's public service only returns the newest 1,000 events. Re-running the
  script periodically is the only way to accumulate a longer AFAD history.
- AFAD's old endpoint (`https://deprem.afad.gov.tr/apiv2/event/filter`) is
  retired and no longer returns JSON.
- Kandilli/KOERI was considered but has no public API or historical endpoint:
  its website only publishes the latest ~500 events as an HTML page, so it was
  not used.

### Output columns

| Column | Description |
|--------|-------------|
| `Source` | `AFAD`, `USGS` or `EMSC` |
| `EventID` | Source event ID; USGS/EMSC IDs are prefixed (`usgs-...`, `emsc-...`) to avoid collisions |
| `Date` | Origin time, UTC, ISO 8601 |
| `Latitude`, `Longitude` | Decimal degrees |
| `Depth` | Depth in km |
| `Magnitude` | Magnitude value |
| `Type` | Magnitude type (e.g. `ML`, `MW`, `md`) |
| `Rms` | Location RMS, when the source provides it |
| `Location` | Place description |
| `Country`, `Province`, `District`, `Neighborhood` | AFAD only; blank for USGS/EMSC |
| `isEventUpdate`, `lastUpdateDate` | AFAD only; blank for USGS/EMSC |

Blank fields mean the source does not provide that information.

### Usage

Requirements: Python 3.7+ and an internet connection. Only the standard
library is used, so there is nothing to install.

```bash
python3 fetch_earthquakes.py
```

The script:

1. downloads AFAD's latest 1,000 events and merges them into the CSV by `EventID`,
2. downloads USGS history the first time (skipped once USGS rows exist),
3. downloads EMSC history the first time (skipped once EMSC rows exist),
4. rewrites `data/earthquakes.csv` sorted by date.

Run it periodically to keep collecting AFAD events beyond the 1,000-event
window, for example with cron:

```cron
0 6 * * * cd /path/to/Group12-Data-Sience && python3 fetch_earthquakes.py
```

Do not delete `data/earthquakes.csv` if you want to keep the AFAD history you
have already accumulated; a new file only starts from the current 1,000-event
window (plus the full USGS/EMSC history). To force a clean re-download of the
historical sources, remove their rows from the CSV (or delete the file) and run
the script again.

If EMSC is temporarily unavailable, the script prints a warning and still saves
the AFAD + USGS data; the next run retries EMSC.

### Caveats

- The catalog mixes three networks. Magnitudes, locations and magnitude types
  are not directly comparable across sources, so filter by `Source` or `Type`
  when that matters.
- The bounding box also includes nearby events outside Turkey (e.g. the Aegean
  and Georgia).
- USGS covers M3+, EMSC covers M2–2.99, and AFAD covers the most recent 1,000
  events at all magnitudes. The catalog is therefore not complete at low
  magnitudes before December 2026.

Please cite AFAD, USGS and EMSC as the data sources when using this dataset.

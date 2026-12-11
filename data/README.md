# Raw data — AFAD earthquake catalogue

Milestone 2 (Data collection), AIEN4101 Fall 2026, Group 12.
Source and attribution: **AFAD** (Disaster and Emergency Management Presidency,
Türkiye), earthquake event catalogue — <https://deprem.afad.gov.tr/event-catalog>.

Nothing in this folder is edited. Every file is the exact response of the AFAD
service or the exact file produced by the catalogue's "Download" button. All
cleaning, filtering and magnitude handling belong to the preprocessing milestone.

## Layout

```
data/raw/afad/          one JSON response per API chunk, byte for byte
                        afad_YYYY-MM.json            monthly chunk
                        afad_YYYY-MM-DD_YYYY-MM-DD.json   weekly/daily sub-chunk
data/raw/afad_manual/   catalogue exported by hand from the web page (unchanged)
                        data.csv                  the export read by the notebook
                        data.xlsx                 the same export in Excel format
logs/manifest.csv       one row per chunk: dates, URL, HTTP status, rows, bytes,
                        sha256, retrieval time, attempts, method (api|manual_csv)
logs/splits.csv         every chunk that had to be split, and why
logs/api_check.md       what the API accepts and returns (Step 2 of the brief)
```

## How the data was obtained

### 1. Public web service (automatic, `scripts/collect_afad.py`)

Endpoint: `https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter`
(the address in the proposal, `https://deprem.afad.gov.tr/apiv2/event/filter`,
answers with a 302 redirect to this host).

```bash
uv run python scripts/collect_afad.py --dry-run        # 143 monthly chunks, no request
uv run python scripts/collect_afad.py                  # real collection
uv run python scripts/collect_afad.py --start 2026-12-01T00:00:00 --end 2026-12-12T00:00:00
```

The script sends one request at a time with a 2.5 s pause, retries up to 4 times
(5, 15, 45, 120 s) on network errors, 429 and 5xx, stores each response unmodified,
and skips any chunk already in the manifest with a matching sha256. A chunk that
returns the 1 000-event cap or times out is split into weeks, then into days, and
the split is written to `logs/splits.csv`.

### 2. Manual catalogue export (history before December 2026)

In October 2026 AFAD changed the public service: it now returns **only the latest
1 000 events** (about ten days) and ignores `start`/`end` for older dates. The
history is exported by hand from the catalogue page:

1. open <https://deprem.afad.gov.tr/event-catalog>;
2. set **Date Range** to `2015-01-01 00:00` → `2026-11-30 23:59` with the **UTC**
   time zone selected;
3. set **Latitude Range** `35.5` → `42.5` and **Longitude Range** `25.2` → `45.2`;
4. leave depth and magnitude empty (no magnitude filter: Mc is estimated later);
5. press **Filter**, check the row count, then **Download**;
6. drop the file in `data/raw/afad_manual/` without renaming or editing it, and
   register it:

```bash
uv run python scripts/import_afad_manual.py data/raw/afad_manual/data.csv
```

The registration script never modifies the file: it only computes its sha256,
checks the period and the bounding box, and appends a `method=manual_csv` row to
the manifest.

## How to use it

`notebooks/first_look.ipynb` loads every JSON file in `data/raw/afad/` and every
export in `data/raw/afad_manual/`, adds a `source_file` column, and reproduces the
row accounting, the data-quality tables and the figures of the collection report.
Nothing is dropped: duplicates, updated events and out-of-box events are counted
and flagged, not corrected.

## Column reference

| Column | Meaning |
|---|---|
| `eventID` | AFAD event identifier |
| `date` | origin time, ISO 8601, **UTC** |
| `latitude`, `longitude` | epicentre, decimal degrees |
| `depth` | focal depth, km |
| `magnitude` | magnitude value (one per event) |
| `type` | magnitude type (`ML`, `Mw`, `Md`, `mb`, …) |
| `location`, `province`, `district`, `neighborhood`, `country` | place names |
| `rms` | location residual, when provided |
| `isEventUpdate`, `lastUpdateDate` | AFAD revision flag and time |

## Size and versioning

The raw files are committed to Git as long as they stay under about 50 MB in
total, because the course asks for the raw data to be handed in. Above that
threshold, `.gitignore` is uncommented and only `logs/manifest.csv` (with the
sha256 of every file) is versioned.

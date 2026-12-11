# AFAD event web service — API check (Step 2)

Date of checks: **2026-12-11** (UTC).
Operator: Riyad Larbaoui (AIEN4101, Group 12).
User-Agent used: `AIEN4101-Group12 (student project; contact riyad.larbaoui@isikun.edu.tr)`.
All requests were sent one at a time with a 2–3 s pause.

## 1. Endpoints

| Endpoint | Result |
|---|---|
| `https://deprem.afad.gov.tr/apiv2/event/filter` | **HTTP 302**, empty body. The old address redirects. |
| `https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter` | **HTTP 200**, JSON. This is the address that answers. |
| `https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event` (address advertised in the October 2026 documentation) | **HTTP 503** — upstream `depremapiservis.afad.gov.tr:80` refuses the connection. |
| `https://deprem.afad.gov.tr/EventData/GetEventsByFilter` (API used by the catalogue web page for history) | **HTTP 401** `{"code":"session_required","reason":"missing"}` — browser-session API, not a public endpoint. |

## 2. Parameters

The official documentation page (`https://deprem.afad.gov.tr/event-service`, October 2026 revision) lists:

| Group | Parameters |
|---|---|
| Time | `start`, `end` (UTC, `YYYY-MM-DDThh:mm:ss` or `YYYY-MM-DD`) |
| Geography | `minlat`, `maxlat`, `minlon`, `maxlon`, or `maxrad`/`minrad` + centre |
| Depth | `mindepth`, `maxdepth` |
| Magnitude | `minmag`, `maxmag`, `magtype` |
| Misc | `limit` (1–1000), `offset`, `orderby` (`timedesc`, `time`, `magnitudedesc`, `magnitude`) |
| Format | `json`, `xml`, `csv`, `kml`, `geojson` |
| Single event | `eventid` |

The page is explicit on two points:

> "The service provides the latest 1000 earthquakes; `start` and `end` are no longer required."
> "All dates and times are in **UTC** (Turkey time = UTC+3). `start` and `end` must also be given in UTC."

## 3. What the service actually returns

Test window: Pazarcık mainshock, `2023-02-06T00:00:00` → `2023-02-06T02:00:00`, bbox 35.5–42.5 N / 25.2–45.2 E.

| Request | Response |
|---|---|
| `start`/`end` + bbox | HTTP 200, `[]` (empty) |
| `start=2023-02-06` + bbox (date only) | HTTP 200, `[]` |
| inverted range (`start` > `end`) | HTTP 400 `Parameter Exception` — the range is validated, so `start`/`end` are **recognised** |
| `start=2015-01-01`, `end=2027-01-01`, no bbox | HTTP 200, **974 events**, all from 2026-12-01 → 2026-12-11 |
| `limit=1000` alone | HTTP 200, the same 974 most recent events |
| `offset=1000`, `offset=5000`, `offset=50000` | HTTP 200, `[]` |
| `format=json` on the 2023 window | `[]` |

**Conclusion.** `start`/`end` are accepted and validated, but the service only serves events from roughly the **last ten days**, hard-capped at **1 000 events per call and 1 000 events in total** (`offset` beyond 999 returns nothing). There is no way to reach 2015–2026 through this public endpoint. In other words the result cap is real but it is not the only limit: the archive behind the endpoint was removed in the October 2026 revision of the service.

## 4. Time zone of `date`

The `date` field of the most recent events is UTC. The documentation confirms all timestamps are UTC and that Turkey time is UTC+3. Nothing is converted in the raw files; the local time will be derived at preprocessing time if needed.

Sanity check used: the Pazarcık event is at 01:17 UTC = 04:17 TRT. A service answering in local time would show ~04:17 for the same event; the documentation and the December 2026 records rule this out.

## 5. Fields returned (JSON)

| Field | Type | Example |
|---|---|---|
| `eventID` | string | `"736933"` |
| `location` | string | `"Merkez (Bolu)"` |
| `latitude`, `longitude` | string (decimal degrees) | `"40.86283"`, `"31.70167"` |
| `depth` | string (km) | `"6.75"` |
| `type` | string (magnitude type) | `"ML"` |
| `magnitude` | string | `"0.6"` |
| `country`, `province`, `district`, `neighborhood` | string | `"Türkiye"`, `"Bolu"`, `"Merkez"`, `"Mesciçele"` |
| `rms` | string | `"0.04"` |
| `date` | ISO 8601 string, UTC | `"2026-12-11T12:53:39"` |
| `isEventUpdate` | boolean | `false` |
| `lastUpdateDate` | ISO 8601 string or `null` | `null` |

## 6. Decision

The public AFAD service cannot deliver the 2015–2026 history required by the proposal. The plan therefore has two documented parts:

1. **`scripts/collect_afad.py`** stays the collection code for the public API. It works, is idempotent and resumable, and records the 1 000-event cap. Run today it captures the current ~10-day window (`data/raw/afad/`).
2. **Manual catalogue export** (`https://deprem.afad.gov.tr/event-catalog`, "Download" button) supplies the 2015–2026 history. The file is stored unchanged in `data/raw/afad_manual/`, recorded in the manifest with `method=manual_csv`, and described in the Procedure section of the report.

This deviation from the proposal and the reasons for it are reported in the Procedure and Lessons learned sections of the collection report.

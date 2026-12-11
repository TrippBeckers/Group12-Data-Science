#!/usr/bin/env python3
"""Register an AFAD catalogue file exported by hand from the public web page.

The AFAD public web service stopped serving history in October 2026 (it now returns
only the latest 1 000 events). The full 2015-2026 catalogue is therefore obtained
through the "Download" button of https://deprem.afad.gov.tr/event-catalog, and this
script does three things and nothing else:

1. computes the sha256 of the exported file, without ever modifying it;
2. checks that the file covers the project period and bounding box;
3. appends one row to ``logs/manifest.csv`` with ``method=manual_csv``.

The file itself stays exactly as downloaded, in ``data/raw/afad_manual/``. Parsing
for the report is done read-only by ``notebooks/first_look.ipynb``.

Usage
-----
    python scripts/import_afad_manual.py data/raw/afad_manual/catalog.xlsx
    python scripts/import_afad_manual.py data/raw/afad_manual/*.xlsx --dry-run
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "logs" / "manifest.csv"
CHECK = ROOT / "logs" / "manual_export_check.json"

MANIFEST_FIELDS = [
    "chunk",
    "start",
    "end",
    "url",
    "http_status",
    "n_events",
    "bytes",
    "sha256",
    "retrieved_at_utc",
    "attempts",
    "method",
]

# Column names can come from the Excel export or from the CSV of the same page.
ALIASES = {
    "date": ["date", "date(utc)", "date (utc)", "tarih", "origin time", "time"],
    "latitude": ["latitude", "lat", "enlem"],
    "longitude": ["longitude", "lon", "boylam"],
    "depth": ["depth", "derinlik", "depth/km"],
    "magnitude": ["magnitude", "mag", "büyüklük", "buyukluk"],
    "type": ["type", "magtype", "tür", "tur"],
    "eventid": ["eventid", "event id", "event_id", "eaeventid"],
    "location": ["location", "yer", "place"],
}


def canonical_name(column: str) -> str | None:
    lowered = str(column).strip().lower()
    for name, candidates in ALIASES.items():
        if lowered in candidates:
            return name
    return None


def read_export(path: Path) -> pd.DataFrame:
    """Read an AFAD export without changing it (xlsx, csv or tsv)."""
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    for separator in (",", ";", "\t", "|"):
        try:
            frame = pd.read_csv(path, sep=separator, encoding="utf-8-sig")
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue
        if frame.shape[1] > 1:
            return frame
    return pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")


def parse_dates(series: pd.Series) -> pd.Series:
    """Parse AFAD timestamps: ISO 8601 from the API, ``dd.mm.yyyy HH:MM:SS`` from the export."""
    text = series.astype(str).str.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%d.%m.%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        parsed = pd.to_datetime(text, format=fmt, errors="coerce")
        if parsed.notna().mean() > 0.99:
            return parsed
    return pd.to_datetime(text, errors="coerce", dayfirst=True)


def describe(path: Path) -> dict[str, object]:
    frame = read_export(path)
    rename = {column: canonical_name(column) for column in frame.columns}
    frame = frame.rename(columns={old: new for old, new in rename.items() if new})
    missing = [name for name in ("date", "latitude", "longitude", "magnitude") if name not in frame.columns]

    dates = parse_dates(frame["date"]) if "date" in frame.columns else pd.Series(dtype="datetime64[ns]")
    lat = pd.to_numeric(frame.get("latitude"), errors="coerce")
    lon = pd.to_numeric(frame.get("longitude"), errors="coerce")
    outside = int(((lat < 35.5) | (lat > 42.5) | (lon < 25.2) | (lon > 45.2)).sum()) if lat.notna().any() else 0

    payload = path.read_bytes()
    summary = {
        "file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "bytes": len(payload),
        "rows": int(len(frame)),
        "columns": [str(column) for column in frame.columns],
        "missing_expected_columns": missing,
        "first_event": dates.min().isoformat() if dates.notna().any() else None,
        "last_event": dates.max().isoformat() if dates.notna().any() else None,
        "events_outside_bbox": outside,
        "events_without_magnitude": int(frame["magnitude"].isna().sum()) if "magnitude" in frame.columns else None,
        "unique_event_ids": int(frame["eventid"].nunique()) if "eventid" in frame.columns else None,
    }
    return summary


def append_manifest(summary: dict[str, object]) -> None:
    new_file = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(
            {
                "chunk": Path(str(summary["file"])).name,
                "start": summary["first_event"] or "",
                "end": summary["last_event"] or "",
                "url": "https://deprem.afad.gov.tr/event-catalog (manual download)",
                "http_status": "manual",
                "n_events": summary["rows"],
                "bytes": summary["bytes"],
                "sha256": summary["sha256"],
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "attempts": 1,
                "method": "manual_csv",
            }
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", help="exported catalogue file(s)")
    parser.add_argument("--dry-run", action="store_true", help="check only, do not touch the manifest")
    args = parser.parse_args(argv)

    summaries = []
    for name in args.files:
        path = Path(name)
        if not path.exists():
            print(f"missing file: {path}", file=sys.stderr)
            return 1
        summary = describe(path)
        summaries.append(summary)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        if not args.dry_run:
            append_manifest(summary)

    CHECK.parent.mkdir(parents=True, exist_ok=True)
    CHECK.write_text(json.dumps(summaries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nmanifest: {MANIFEST}\ncheck:    {CHECK}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

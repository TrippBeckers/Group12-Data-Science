#!/usr/bin/env python3
"""Collect AFAD earthquake events in monthly chunks, keeping every response byte for byte.

The script talks to the public AFAD event web service, one request at a time with a
polite pause, and writes the *raw* response body of each chunk to
``data/raw/afad/afad_YYYY-MM.json``. Nothing is parsed, cleaned or re-serialised:
the bytes received are the bytes on disk, and their sha256 is recorded in
``logs/manifest.csv`` so that a later run can prove the file is unchanged.

Re-running is safe. A chunk already present in the manifest with the same sha256 is
skipped, so an interrupted collection resumes where it stopped.

If a chunk reaches the service result cap (1 000 events) or times out, it is split
into weeks and then into days, and every split is noted in ``logs/splits.csv``.

Usage
-----
    python scripts/collect_afad.py --dry-run
    python scripts/collect_afad.py
    python scripts/collect_afad.py --start 2026-12-01 --end 2026-12-12

The script is deliberately dependency-light: only ``requests`` is required.
"""

from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import logging
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

import requests

# --- Fixed collection parameters -------------------------------------------------

#: Working address of the public service. The address quoted in the proposal
#: (``https://deprem.afad.gov.tr/apiv2/event/filter``) answers with a 302 redirect
#: to this host; see logs/api_check.md.
BASE_URL = "https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter"

#: Bounding box of the project (Türkiye plus the 50 km coastal buffer).
BBOX = {"minlat": 35.5, "maxlat": 42.5, "minlon": 25.2, "maxlon": 45.2}

#: Project period, as fixed in the proposal.
DEFAULT_START = "2015-01-01T00:00:00"
DEFAULT_END = "2026-11-30T23:59:59"

#: The service caps a response at 1 000 events. A chunk that returns exactly this
#: many rows is considered truncated and is split.
RESULT_CAP = 1000

#: Polite pause between two requests, in seconds (the brief asks for 2-3 s).
DEFAULT_SLEEP = 2.5

#: Retry delays after a network error, a 429 or a 5xx, in seconds.
RETRY_DELAYS = (5, 15, 45, 120)

#: Identifies the team in the request headers, as requested by the brief.
USER_AGENT = (
    "AIEN4101-Group12 (student project on Turkish seismicity; "
    "Riyad Larbaoui, Tripp Beckers, Salma Zoubai)"
)

TIMEOUT = 60

# --- Paths -----------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "afad"
MANIFEST = ROOT / "logs" / "manifest.csv"
SPLITS = ROOT / "logs" / "splits.csv"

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

log = logging.getLogger("collect_afad")


# --- Chunk generation ------------------------------------------------------------


def _parse(value: str) -> datetime:
    """Parse an ISO 8601 timestamp, accepting a date-only value."""
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unrecognised timestamp: {value!r}")


def _end_of_month(moment: datetime) -> datetime:
    last_day = calendar.monthrange(moment.year, moment.month)[1]
    return moment.replace(day=last_day, hour=23, minute=59, second=59)


def monthly_chunks(start: datetime, end: datetime) -> Iterator[tuple[datetime, datetime]]:
    """Yield one (start, end) pair per calendar month, clipped to the project period."""
    cursor = start.replace(day=1, hour=0, minute=0, second=0)
    while cursor <= end:
        chunk_start = max(cursor, start)
        chunk_end = min(_end_of_month(cursor), end)
        if chunk_start <= chunk_end:
            yield chunk_start, chunk_end
        cursor = _end_of_month(cursor) + timedelta(seconds=1)


def sub_chunks(start: datetime, end: datetime, step_days: int) -> list[tuple[datetime, datetime]]:
    """Split a range into fixed-length pieces (7 days for weeks, 1 day for days)."""
    pieces: list[tuple[datetime, datetime]] = []
    cursor = start
    while cursor <= end:
        piece_end = min(
            cursor.replace(hour=0, minute=0, second=0) + timedelta(days=step_days) - timedelta(seconds=1),
            end,
        )
        pieces.append((cursor, piece_end))
        cursor = piece_end + timedelta(seconds=1)
    return pieces


def chunk_label(start: datetime, end: datetime, level: int) -> str:
    """File stem for a chunk: month level uses YYYY-MM, finer levels use both dates."""
    if level == 0:
        return start.strftime("%Y-%m")
    return f"{start:%Y-%m-%d}_{end:%Y-%m-%d}"


# --- Manifest --------------------------------------------------------------------


def read_manifest() -> dict[str, dict[str, str]]:
    if not MANIFEST.exists():
        return {}
    with MANIFEST.open(newline="", encoding="utf-8") as handle:
        return {row["chunk"]: row for row in csv.DictReader(handle)}


def append_manifest(row: dict[str, object]) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    new_file = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def append_split(parent: str, children: list[str], reason: str) -> None:
    SPLITS.parent.mkdir(parents=True, exist_ok=True)
    new_file = not SPLITS.exists()
    with SPLITS.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(["parent", "reason", "children", "logged_at_utc"])
        writer.writerow([parent, reason, ";".join(children), datetime.now(timezone.utc).isoformat(timespec="seconds")])


# --- HTTP ------------------------------------------------------------------------


def build_url(start: datetime, end: datetime) -> str:
    params = {
        "start": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
        "minlat": BBOX["minlat"],
        "maxlat": BBOX["maxlat"],
        "minlon": BBOX["minlon"],
        "maxlon": BBOX["maxlon"],
        "format": "json",
    }
    query = "&".join(f"{key}={value}" for key, value in params.items())
    return f"{BASE_URL}?{query}"


def fetch(url: str) -> tuple[int, bytes, int]:
    """GET ``url`` with retries. Returns (status, body, attempts).

    Retries on connection errors, timeouts, 429 and 5xx with the delays given in
    RETRY_DELAYS. A 4xx other than 429 is returned immediately: retrying will not
    fix a malformed request.
    """
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    attempts = 0
    for delay in (0, *RETRY_DELAYS):
        if delay:
            log.warning("retrying in %ss", delay)
            time.sleep(delay)
        attempts += 1
        try:
            response = requests.get(url, headers=headers, timeout=TIMEOUT)
        except (requests.ConnectionError, requests.Timeout) as error:
            log.warning("network error on attempt %d: %s", attempts, error)
            continue
        if response.status_code == 429 or 500 <= response.status_code < 600:
            log.warning("HTTP %s on attempt %d", response.status_code, attempts)
            continue
        return response.status_code, response.content, attempts
    raise RuntimeError(f"giving up after {attempts} attempts: {url}")


# --- Collection ------------------------------------------------------------------


@dataclass
class Collected:
    chunk: str
    path: Path
    n_events: int
    status: int


def collect_chunk(
    start: datetime,
    end: datetime,
    level: int,
    manifest: dict[str, dict[str, str]],
    dry_run: bool,
    counters: dict[str, int],
) -> list[Collected]:
    """Collect one chunk, splitting it if the response is truncated or times out."""
    label = chunk_label(start, end, level)
    path = RAW_DIR / f"afad_{label}.json"
    known = manifest.get(label)

    # Resume: the file exists and its sha256 matches the manifest, nothing to do.
    if known and path.exists():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest == known["sha256"]:
            counters["skipped"] += 1
            log.info("skip %s (already collected, sha256 ok)", label)
            return [Collected(label, path, int(known["n_events"]), int(known["http_status"]))]

    url = build_url(start, end)
    if dry_run:
        counters["planned"] += 1
        print(f"[dry-run] {label:24s} {start:%Y-%m-%dT%H:%M:%S} -> {end:%Y-%m-%dT%H:%M:%S}")
        print(f"          {url}")
        return []

    body, status, attempts = b"", 0, 0
    try:
        status, body, attempts = fetch(url)
    except RuntimeError as error:
        log.error("%s", error)
        status, body, attempts = 0, b"", attempts

    truncated = False
    n_events = 0
    if status == 200 and body:
        try:
            payload = json.loads(body)
            n_events = len(payload) if isinstance(payload, list) else 0
        except json.JSONDecodeError:
            n_events = 0
            log.warning("%s: response is not JSON, keeping the raw bytes anyway", label)
        truncated = n_events >= RESULT_CAP

    timed_out = status == 0

    if (truncated or timed_out) and level < 2:
        reason = f"cap({n_events})" if truncated else "timeout"
        children = sub_chunks(start, end, 7 if level == 0 else 1)
        child_labels = [chunk_label(a, b, level + 1) for a, b in children]
        append_split(label, child_labels, reason)
        log.warning("%s split into %d chunks (%s)", label, len(children), reason)
        collected: list[Collected] = []
        for child_start, child_end in children:
            time.sleep(DEFAULT_SLEEP)
            collected += collect_chunk(child_start, child_end, level + 1, manifest, dry_run, counters)
        return collected

    # Write the raw bytes exactly as received, then record them.
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    digest = hashlib.sha256(body).hexdigest()

    append_manifest(
        {
            "chunk": label,
            "start": start.strftime("%Y-%m-%dT%H:%M:%S"),
            "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
            "url": url,
            "http_status": status,
            "n_events": n_events,
            "bytes": len(body),
            "sha256": digest,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "attempts": attempts,
            "method": "api",
        }
    )
    if truncated:
        log.error("%s still capped at day level: the month may be incomplete", label)
    counters["collected"] += 1
    log.info("%s: %d events, %d bytes, HTTP %s", label, n_events, len(body), status)
    return [Collected(label, path, n_events, status)]


def setup_logging() -> None:
    (ROOT / "logs").mkdir(parents=True, exist_ok=True)
    target = ROOT / "logs" / f"collect_{datetime.now(timezone.utc):%Y%m%d}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(message)s",
        handlers=[logging.FileHandler(target, encoding="utf-8"), logging.StreamHandler()],
    )


def main(argv: list[str] | None = None) -> int:
    global RAW_DIR
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", default=DEFAULT_START, help="period start (UTC), default 2015-01-01T00:00:00")
    parser.add_argument("--end", default=DEFAULT_END, help="period end (UTC), default 2026-11-30T23:59:59")
    parser.add_argument("--outdir", default=str(RAW_DIR), help="directory for the raw responses")
    parser.add_argument("--dry-run", action="store_true", help="print the planned requests without sending them")
    args = parser.parse_args(argv)

    RAW_DIR = Path(args.outdir)
    start, end = _parse(args.start), _parse(args.end)
    if start > end:
        parser.error("--start must be earlier than --end")

    setup_logging()
    log.info("collection %s -> %s, bbox %s, cap %d", start, end, BBOX, RESULT_CAP)

    manifest = read_manifest()
    counters = {"collected": 0, "skipped": 0, "planned": 0}
    results: list[Collected] = []
    for chunk_start, chunk_end in monthly_chunks(start, end):
        results += collect_chunk(chunk_start, chunk_end, 0, manifest, args.dry_run, counters)
        if not args.dry_run:
            time.sleep(DEFAULT_SLEEP)

    if args.dry_run:
        print(f"\n{counters['planned']} chunks planned, none requested.")
        return 0

    total = sum(item.n_events for item in results)
    failures = [item.chunk for item in results if item.status != 200]
    print(
        f"\n{counters['collected']} chunks collected, {counters['skipped']} skipped, "
        f"{total} events. Manifest: {MANIFEST}"
    )
    if failures:
        print(f"chunks with a non-200 status: {', '.join(failures)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

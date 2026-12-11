#!/usr/bin/env python3
"""Fetch AFAD's latest 1000 earthquakes plus USGS and EMSC history into one CSV.

AFAD only serves the newest 1000 events, so USGS fills the older M3+ record and
EMSC fills the M2.0-2.99 record. Re-running accumulates AFAD events; the
historical USGS/EMSC data is fetched once and kept forever.
"""
import csv
import io
import os
import time
import urllib.request

AFAD_URL = "https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter?limit=1000&format=csv"
USGS_URL = (
    "https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&limit=20000"
    "&starttime=1970-01-01&minmagnitude=3"
    "&minlatitude=35.8&maxlatitude=42.2&minlongitude=25.6&maxlongitude=44.8"
)
EMSC_URL = (
    "https://www.seismicportal.eu/fdsnws/event/1/query?format=text&limit=20000"
    "&minmagnitude=2&maxmagnitude=2.99"
    "&minlatitude=35.8&maxlatitude=42.2&minlongitude=25.6&maxlongitude=44.8"
)
EMSC_START_YEAR = 2000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "earthquakes.csv")

FIELDS = ["Source", "EventID", "Date", "Latitude", "Longitude", "Depth",
          "Magnitude", "Type", "Rms", "Location", "Country", "Province",
          "District", "Neighborhood", "isEventUpdate", "lastUpdateDate"]


def fetch_text(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=180) as response:
                return response.read().decode("utf-8-sig")
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2)  # EMSC occasionally answers 500 for a valid query


def fetch_csv(url):
    return list(csv.DictReader(io.StringIO(fetch_text(url))))


def seconds(timestamp):
    return timestamp.rstrip("Z").split(".")[0] if timestamp else ""


def emsc_rows(starttime, endtime):
    reader = csv.reader(
        io.StringIO(fetch_text(f"{EMSC_URL}&starttime={starttime}&endtime={endtime}")),
        delimiter="|",
    )
    header = [name.lstrip("#") for name in next(reader)]
    for values in reader:
        if values and not values[0].startswith("#"):
            yield dict(zip(header, values))


def read_existing():
    if not os.path.exists(OUT):
        return []
    with open(OUT, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row.setdefault("Source", "AFAD")  # old files had no Source column
    return rows


def main():
    existing = read_existing()
    afad = fetch_csv(AFAD_URL)

    rows = {row["EventID"]: row for row in existing}
    for row in afad:
        row["Source"] = "AFAD"
        rows[row["EventID"]] = row
    oldest = min(row["Date"] for row in rows.values() if row["Source"] == "AFAD")

    # USGS and EMSC history only needs fetching once; AFAD rows are kept forever.
    if not any(row["Source"] == "USGS" for row in rows.values()):
        for row in fetch_csv(f"{USGS_URL}&endtime={oldest}"):
            rows[f"usgs-{row['id']}"] = {
                "Source": "USGS",
                "EventID": f"usgs-{row['id']}",
                "Date": seconds(row["time"]),
                "Latitude": row["latitude"],
                "Longitude": row["longitude"],
                "Depth": row["depth"],
                "Magnitude": row["mag"],
                "Type": row["magType"],
                "Rms": row["rms"],
                "Location": row["place"],
                "Country": "",
                "Province": "",
                "District": "",
                "Neighborhood": "",
                "isEventUpdate": "False",
                "lastUpdateDate": seconds(row["updated"]),
            }

    if not any(row["Source"] == "EMSC" for row in rows.values()):
        fetched = {}
        try:
            end_year = int(oldest[:4])
            for year in range(EMSC_START_YEAR, end_year + 1):
                # Half-year chunks keep each response under EMSC's 20,000-row cap.
                for start, end in (
                    (f"{year}-01-01", f"{year}-07-01"),
                    (f"{year}-07-01", f"{year + 1}-01-01"),
                ):
                    endtime = min(end, oldest)
                    if start >= oldest:
                        continue
                    for row in emsc_rows(start, endtime):
                        fetched[f"emsc-{row['EventID']}"] = {
                            "Source": "EMSC",
                            "EventID": f"emsc-{row['EventID']}",
                            "Date": seconds(row["Time"]),
                            "Latitude": row["Latitude"],
                            "Longitude": row["Longitude"],
                            "Depth": row["Depth/km"],
                            "Magnitude": row["Magnitude"],
                            "Type": row["MagType"],
                            "Rms": "",
                            "Location": row["EventLocationName"],
                            "Country": "",
                            "Province": "",
                            "District": "",
                            "Neighborhood": "",
                            "isEventUpdate": "False",
                            "lastUpdateDate": "",
                        }
        except OSError as error:
            print(f"EMSC unavailable, continuing without it: {error}")
            fetched = {}
        rows.update(fetched)

    ordered = sorted(rows.values(), key=lambda row: (row["Date"], row["EventID"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows({key: row.get(key, "") for key in FIELDS} for row in ordered)

    counts = {}
    for row in ordered:
        counts[row["Source"]] = counts.get(row["Source"], 0) + 1
    print(f"{len(ordered)} total {counts} in {OUT}")


if __name__ == "__main__":
    main()

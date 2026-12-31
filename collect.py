"""
Indego Bike Availability: Data Collection

This script records the number of bikes and docks available at each Indego
station in Philadelphia. The data comes from Indego's public live feed.
Each run is saved as a separate CSV file, with times in UTC.
"""

import csv
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = "https://gbfs.bcycle.com/bcycle_indego"
DATA_DIR = Path(__file__).resolve().parent / "data"

STATUS_COLUMNS = [
    "collected_at", "station_id", "bikes", "classic", "electric", "docks",
    "is_installed", "is_renting", "is_returning", "last_reported",
]
STATION_COLUMNS = ["station_id", "name", "lat", "lon"]


def fetch_stations(feed, attempts=3):
    """Return the list of stations from a feed. Failed requests are repeated."""
    request = urllib.request.Request(
        f"{BASE_URL}/{feed}.json",
        headers={"User-Agent": "indego-availability-student-project"},
    )
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                stations = json.load(response)["data"]["stations"]
            if not stations:
                raise ValueError(f"{feed} returned no stations")
            return stations
        except (OSError, ValueError, KeyError) as error:
            print(f"{feed}: attempt {attempt} failed: {error}")
            if attempt == attempts:
                raise
            time.sleep(5 * attempt)


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    status = fetch_stations("station_status")
    now = datetime.now(timezone.utc)

    rows = []
    for s in status:
        types = s.get("num_bikes_available_types") or {}
        rows.append({
            "collected_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "station_id": s["station_id"],
            "bikes": s.get("num_bikes_available"),
            "classic": types.get("classic"),
            "electric": types.get("electric"),
            "docks": s.get("num_docks_available"),
            "is_installed": s.get("is_installed"),
            "is_renting": s.get("is_renting"),
            "is_returning": s.get("is_returning"),
            "last_reported": s.get("last_reported"),
        })

    path = DATA_DIR / "snapshots" / now.strftime("%Y-%m-%d") / now.strftime("%H%M%S.csv")
    write_csv(path, STATUS_COLUMNS, rows)
    print(f"Saved {len(rows)} stations to {path}")

    # Station names and locations are stored separately for mapping.
    try:
        info = fetch_stations("station_information")
        details = [{c: s.get(c) for c in STATION_COLUMNS} for s in info]
        details.sort(key=lambda s: s["station_id"])
        write_csv(DATA_DIR / "stations.csv", STATION_COLUMNS, details)
    except Exception as error:
        print(f"Station details not updated: {error}")


if __name__ == "__main__":
    main()

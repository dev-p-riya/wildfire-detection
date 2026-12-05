import csv
import io
from datetime import datetime, timezone

import requests

from .models import Hotspot

BASE_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
CONFIDENCE = {"l": "low", "n": "nominal", "h": "high"}


def fetch_csv(map_key, source, bbox, days, date=None):
    url = f"{BASE_URL}/{map_key}/{source}/{bbox}/{days}"
    if date:
        url += f"/{date}"
    response = requests.get(url, timeout=60)
    if not response.text.startswith("latitude"):
        raise ValueError(f"FIRMS error: {response.text[:200]}")
    return response.text


def parse_csv(text, source):
    hotspots = []
    for row in csv.DictReader(io.StringIO(text)):
        when = f"{row['acq_date']} {row['acq_time'].zfill(4)}"
        acquired = datetime.strptime(when, "%Y-%m-%d %H%M")
        hotspots.append(Hotspot(
            source=source,
            satellite=row["satellite"],
            latitude=float(row["latitude"]),
            longitude=float(row["longitude"]),
            acquired_at=acquired.replace(tzinfo=timezone.utc),
            brightness=float(row["bright_ti4"]),
            frp=float(row["frp"]),
            confidence=CONFIDENCE.get(row["confidence"], row["confidence"]),
            daynight=row["daynight"],
        ))
    return hotspots
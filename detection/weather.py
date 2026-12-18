import time
from collections import defaultdict
from datetime import date

import requests

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
BLOCK = 3  # dataset squares per weather block (3 x 0.1 = 0.3 degrees)


def block_of(i, j):
    return i // BLOCK, j // BLOCK


def _download(url, params, tries=5):
    """Ask the weather service, waiting and retrying if it is busy."""
    for attempt in range(tries):
        try:
            response = requests.get(url, params=params, timeout=90)
        except requests.RequestException:
            time.sleep(10 * (attempt + 1))
            continue
        if response.status_code == 200:
            return response.json()
        if response.status_code == 429 or response.status_code >= 500:
            time.sleep(30 * (attempt + 1))  # too many requests: wait, then retry
            continue
        raise RuntimeError(f"Weather service error {response.status_code}: {response.text[:200]}")
    raise RuntimeError("The weather service kept failing. Wait a while and run the command again.")


def _to_daily(hourly):
    """Reduce hourly weather to one row per UTC day."""
    days = defaultdict(lambda: {"temp": [], "humidity": [], "wind": [], "rain": []})
    rows = zip(hourly["time"], hourly["temperature_2m"], hourly["relative_humidity_2m"],
               hourly["wind_speed_10m"], hourly["precipitation"])
    for stamp, temp, humidity, wind, rain in rows:
        day = days[stamp[:10]]
        for key, value in (("temp", temp), ("humidity", humidity), ("wind", wind), ("rain", rain)):
            if value is not None:
                day[key].append(value)

    result = {}
    for text, d in days.items():
        result[date.fromisoformat(text)] = {
            "temp_max": max(d["temp"]) if d["temp"] else None,
            "rh_min": min(d["humidity"]) if d["humidity"] else None,
            "wind_max": max(d["wind"]) if d["wind"] else None,
            "rain": sum(d["rain"]) if d["rain"] else None,
        }
    return result


def fetch_daily(lat, lon, start, end):
    """Past weather (archive) for one point."""
    params = {"latitude": lat, "longitude": lon, "start_date": start.isoformat(),
              "end_date": end.isoformat(), "hourly": HOURLY, "timezone": "UTC"}
    return _to_daily(_download(ARCHIVE_URL, params)["hourly"])


def fetch_forecast_daily(lat, lon, past_days=30, forecast_days=3):
    """The last past_days days plus the forecast, for one point."""
    params = {"latitude": lat, "longitude": lon, "hourly": HOURLY, "past_days": past_days,
              "forecast_days": forecast_days, "timezone": "UTC"}
    return _to_daily(_download(FORECAST_URL, params)["hourly"])
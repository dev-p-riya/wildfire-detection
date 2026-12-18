import time
from datetime import datetime, timedelta, timezone

import pandas as pd
from django.core.management.base import BaseCommand

from detection import modeling
from detection.models import CellDay, LiveRisk, WeatherDay
from detection.weather import block_of, fetch_forecast_daily

SKIP = ["Bare", "Snow and ice", "Moss and lichen"]


def number(value):
    return None if pd.isna(value) else round(float(value), 1)


class Command(BaseCommand):
    help = "Score fire risk for today and the next two days from the weather forecast"

    def handle(self, *args, **options):
        # 1. Past data the model learns from
        train_cells = pd.DataFrame.from_records(
            CellDay.objects.exclude(land_cover__in=SKIP)
            .values("cell_i", "cell_j", "lat", "lon", "date", "land_cover", "fire"))
        train_weather = pd.DataFrame.from_records(
            WeatherDay.objects.values("point_i", "point_j", "date", "rain",
                                      "temp_max", "rh_min", "wind_max"))
        data, cover_columns = modeling.build_table(train_cells, train_weather)

        # 2. The squares to score, and the weather blocks they belong to
        first_day = CellDay.objects.order_by("date").first().date
        all_squares = CellDay.objects.filter(date=first_day)
        squares = pd.DataFrame.from_records(
            all_squares.exclude(land_cover__in=SKIP)
            .values("cell_i", "cell_j", "lat", "lon", "land_cover"))
        blocks = {}
        for i, j, lat, lon in all_squares.values_list("cell_i", "cell_j", "lat", "lon"):
            blocks.setdefault(block_of(i, j), []).append((lat, lon))

        # 3. Recent weather and forecast for each block
        weather_rows = []
        for n, (key, members) in enumerate(sorted(blocks.items()), start=1):
            lat = round(sum(m[0] for m in members) / len(members), 3)
            lon = round(sum(m[1] for m in members) / len(members), 3)
            for day, values in fetch_forecast_daily(lat, lon).items():
                weather_rows.append({"point_i": key[0], "point_j": key[1], "date": day, **values})
            self.stdout.write(f"Weather {n}/{len(blocks)}")
            time.sleep(1)
        live_weather = pd.DataFrame(weather_rows)

        # 4. Every square on today and the next two days
        today = datetime.now(timezone.utc).date()
        days = [today + timedelta(days=k) for k in range(3)]
        live_cells = pd.concat([squares.assign(date=d, fire=False) for d in days],
                               ignore_index=True)
        live, _ = modeling.build_table(live_cells, live_weather)
        for column in cover_columns:
            if column not in live.columns:
                live[column] = 0.0
        live["pct"] = modeling.live_scores(data, cover_columns, live, self.stdout.write)

        # 5. Save
        LiveRisk.objects.all().delete()
        LiveRisk.objects.bulk_create([
            LiveRisk(cell_i=int(r.cell_i), cell_j=int(r.cell_j), lat=r.lat, lon=r.lon,
                     land_cover=r.land_cover, date=r.date.date(), pct=round(float(r.pct), 1),
                     temp_max=number(r.temp_max), rh_min=number(r.rh_min),
                     rain_7d=number(r.rain_7d))
            for r in live.itertuples()
        ], batch_size=2000)
        self.stdout.write(self.style.SUCCESS(
            f"{LiveRisk.objects.count()} risk scores saved for {days[0]} to {days[-1]}"))
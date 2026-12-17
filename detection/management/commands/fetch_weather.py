import time
from datetime import date

from django.core.management.base import BaseCommand

from detection.models import CellDay, WeatherDay
from detection.weather import block_of, fetch_daily


class Command(BaseCommand):
    help = "Download daily weather for each block of the region"

    def add_arguments(self, parser):
        parser.add_argument("start", type=date.fromisoformat)
        parser.add_argument("end", type=date.fromisoformat)

    def handle(self, *args, **options):
        start, end = options["start"], options["end"]
        first_day = CellDay.objects.order_by("date").first().date
        blocks = {}
        cells = CellDay.objects.filter(date=first_day).values_list("cell_i", "cell_j", "lat", "lon")
        for i, j, lat, lon in cells:
            blocks.setdefault(block_of(i, j), []).append((lat, lon))

        done = set(WeatherDay.objects.filter(date=start).values_list("point_i", "point_j"))
        for n, (key, members) in enumerate(sorted(blocks.items()), start=1):
            if key in done:
                continue  # already downloaded, so the command can be re-run safely
            lat = round(sum(m[0] for m in members) / len(members), 3)
            lon = round(sum(m[1] for m in members) / len(members), 3)
            daily = fetch_daily(lat, lon, start, end)
            WeatherDay.objects.bulk_create([
                WeatherDay(point_i=key[0], point_j=key[1], date=day, **values)
                for day, values in daily.items()
            ], ignore_conflicts=True)
            self.stdout.write(f"{n}/{len(blocks)} blocks done")
            time.sleep(1)
        self.stdout.write(self.style.SUCCESS(f"{WeatherDay.objects.count()} weather rows saved"))
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import rasterio
from django.conf import settings
from django.core.management.base import BaseCommand

from detection.landcover import URL, cell_cover, tile_name
from detection.models import CellDay, Hotspot

SIZE = 0.1  # degrees, about 11 km


class Command(BaseCommand):
    help = "Build the cell-day table used for fire risk prediction"

    def add_arguments(self, parser):
        parser.add_argument("start", type=date.fromisoformat)
        parser.add_argument("end", type=date.fromisoformat)

    def handle(self, *args, **options):
        start, end = options["start"], options["end"]
        west, south, east, north = [float(x) for x in settings.REGION_BBOX.split(",")]
        cols = round((east - west) / SIZE)
        rows = round((north - south) / SIZE)

        # 1. Land cover of each square (reads the ESA map over the internet)
        by_tile = {}
        for i in range(rows):
            for j in range(cols):
                s, w = south + i * SIZE, west + j * SIZE
                tile = tile_name(s + SIZE / 2, w + SIZE / 2)
                by_tile.setdefault(tile, []).append((i, j, s, w))
        cover = {}
        for tile, group in by_tile.items():
            self.stdout.write(f"Reading land cover for tile {tile} ...")
            with rasterio.open(URL.format(tile=tile)) as src:
                for i, j, s, w in group:
                    cover[(i, j)] = cell_cover(src, s, w, SIZE)

        # 2. Count hotspots per square and day, ignoring static sources
        first = datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
        after = datetime(end.year, end.month, end.day, tzinfo=timezone.utc) + timedelta(days=1)
        hotspots = (Hotspot.objects
                    .filter(acquired_at__gte=first, acquired_at__lt=after)
                    .exclude(event__possible_static_source=True)
                    .values_list("latitude", "longitude", "acquired_at"))
        counts = Counter()
        for lat, lon, when in hotspots:
            i, j = int((lat - south) // SIZE), int((lon - west) // SIZE)
            if 0 <= i < rows and 0 <= j < cols:
                counts[(i, j, when.date())] += 1

        # 3. One row per square per day
        CellDay.objects.filter(date__gte=start, date__lte=end).delete()
        batch = []
        day = start
        while day <= end:
            for i in range(rows):
                for j in range(cols):
                    n = counts.get((i, j, day), 0)
                    batch.append(CellDay(
                        cell_i=i, cell_j=j,
                        lat=round(south + (i + 0.5) * SIZE, 3),
                        lon=round(west + (j + 0.5) * SIZE, 3),
                        date=day, land_cover=cover[(i, j)], fire=n > 0, hotspots=n,
                    ))
            day += timedelta(days=1)
        CellDay.objects.bulk_create(batch, batch_size=2000)

        # 4. Summary
        fire_days = sum(1 for c in batch if c.fire)
        self.stdout.write(f"{len(batch)} cell-days, {fire_days} with fire "
                          f"({fire_days / len(batch):.1%})")
        total, burning = Counter(), Counter()
        for c in batch:
            total[c.land_cover] += 1
            burning[c.land_cover] += c.fire
        for name, n in total.most_common():
            self.stdout.write(f"  {name}: {n} cell-days, {burning[name] / n:.1%} with fire")
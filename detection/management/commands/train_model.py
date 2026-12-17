import pandas as pd
from django.core.management.base import BaseCommand

from detection import modeling
from detection.models import CellDay, WeatherDay

SKIP = ["Bare", "Snow and ice", "Moss and lichen"]  # almost never burn


class Command(BaseCommand):
    help = "Train and compare fire risk models"

    def handle(self, *args, **options):
        cells = pd.DataFrame.from_records(
            CellDay.objects.exclude(land_cover__in=SKIP)
            .values("cell_i", "cell_j", "lat", "lon", "date", "land_cover", "fire"))
        weather = pd.DataFrame.from_records(
            WeatherDay.objects.values("point_i", "point_j", "date", "rain",
                                      "temp_max", "rh_min", "wind_max"))
        modeling.run(cells, weather, pd.Timestamp("2026-05-01"), self.stdout.write)
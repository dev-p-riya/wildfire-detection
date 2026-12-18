import pandas as pd
from django.core.management.base import BaseCommand

from detection import modeling
from detection.models import CellDay, WeatherDay

SKIP = ["Bare", "Snow and ice", "Moss and lichen"]  # almost never burn


class Command(BaseCommand):
    help = "Train fire risk models on some years and test on another"

    def add_arguments(self, parser):
        parser.add_argument("--test-year", type=int, default=2026)

    def handle(self, *args, **options):
        cells = pd.DataFrame.from_records(
            CellDay.objects.exclude(land_cover__in=SKIP)
            .values("cell_i", "cell_j", "lat", "lon", "date", "land_cover", "fire"))
        weather = pd.DataFrame.from_records(
            WeatherDay.objects.values("point_i", "point_j", "date", "rain",
                                      "temp_max", "rh_min", "wind_max"))
        modeling.run(cells, weather, options["test_year"], self.stdout.write)
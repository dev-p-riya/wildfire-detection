import pandas as pd
from django.core.management.base import BaseCommand

from detection import modeling
from detection.models import CellDay, RiskScore, WeatherDay

SKIP = ["Bare", "Snow and ice", "Moss and lichen"]


class Command(BaseCommand):
    help = "Save a risk rank for every cell-day, for the risk map"

    def handle(self, *args, **options):
        cells = pd.DataFrame.from_records(
            CellDay.objects.exclude(land_cover__in=SKIP)
            .values("cell_i", "cell_j", "lat", "lon", "date", "land_cover", "fire"))
        weather = pd.DataFrame.from_records(
            WeatherDay.objects.values("point_i", "point_j", "date", "rain",
                                      "temp_max", "rh_min", "wind_max"))
        scores = modeling.score_all_years(cells, weather, self.stdout.write)

        RiskScore.objects.all().delete()
        RiskScore.objects.bulk_create([
            RiskScore(cell_i=int(r.cell_i), cell_j=int(r.cell_j), date=r.date.date(), pct=r.pct)
            for r in scores.itertuples()
        ], batch_size=2000)
        self.stdout.write(self.style.SUCCESS(f"{RiskScore.objects.count()} risk scores saved"))
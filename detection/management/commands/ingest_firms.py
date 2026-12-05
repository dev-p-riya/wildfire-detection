from django.conf import settings
from django.core.management.base import BaseCommand

from detection import firms
from detection.models import Hotspot


class Command(BaseCommand):
    help = "Download fire detections from NASA FIRMS"

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=5)
        parser.add_argument("--date")
        parser.add_argument("--source", default="VIIRS_NOAA20_NRT")

    def handle(self, *args, **options):
        source = options["source"]
        text = firms.fetch_csv(
            settings.FIRMS_MAP_KEY, source, settings.REGION_BBOX,
            options["days"], options["date"],
        )
        rows = firms.parse_csv(text, source)
        before = Hotspot.objects.count()
        Hotspot.objects.bulk_create(rows, ignore_conflicts=True)
        new = Hotspot.objects.count() - before
        self.stdout.write(f"{len(rows)} received, {new} new")
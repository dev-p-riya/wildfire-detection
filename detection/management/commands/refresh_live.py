from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.management import call_command
from detection import firms
from detection.models import LiveHotspot

INDIA_BBOX = "67,6,98,37.5"  # west, south, east, north


class Command(BaseCommand):
    help = "Download the latest satellite fire detections for all of India"

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=2)

    def handle(self, *args, **options):
        rows = []
        for source in ["VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT"]:
            text = firms.fetch_csv(settings.FIRMS_MAP_KEY, source, INDIA_BBOX, options["days"])
            for h in firms.parse_csv(text, source):
                rows.append(LiveHotspot(
                    source=h.source, satellite=h.satellite, latitude=h.latitude,
                    longitude=h.longitude, acquired_at=h.acquired_at, frp=h.frp,
                    confidence=h.confidence,
                ))
            self.stdout.write(f"{source}: {len(rows)} detections so far")
        LiveHotspot.objects.all().delete()
        LiveHotspot.objects.bulk_create(rows, batch_size=2000)
        self.stdout.write(self.style.SUCCESS(f"{len(rows)} live detections saved"))
        call_command("label_live")
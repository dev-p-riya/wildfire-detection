from datetime import datetime, timezone

from django.conf import settings
from django.core.management.base import BaseCommand

from detection.models import LiveHotspot, LiveRisk

SIZE = 0.1


class Command(BaseCommand):
    help = "Compare today's risk map with the live satellite detections"

    def handle(self, *args, **options):
        west, south, east, north = [float(x) for x in settings.REGION_BBOX.split(",")]
        today = datetime.now(timezone.utc).date()
        pct = {(r.cell_i, r.cell_j): r.pct for r in LiveRisk.objects.filter(date=today)}
        if not pct:
            self.stdout.write("No risk scores for today. Run: python manage.py score_live")
            return

        detections = LiveHotspot.objects.filter(
            latitude__gte=south, latitude__lte=north, longitude__gte=west, longitude__lte=east)
        scored = in_top10 = in_top25 = 0
        for h in detections:
            key = (int((h.latitude - south) // SIZE), int((h.longitude - west) // SIZE))
            if key in pct:
                scored += 1
                in_top10 += pct[key] >= 90
                in_top25 += pct[key] >= 75
        if not scored:
            self.stdout.write("No detections fall in scored squares.")
            return

        squares = len(pct)
        share10 = sum(1 for p in pct.values() if p >= 90) / squares
        share25 = sum(1 for p in pct.values() if p >= 75) / squares
        self.stdout.write(f"{scored} detections in scored squares (of {detections.count()} in the region)")
        self.stdout.write(f"In top-10% squares: {in_top10 / scored:.0%} of detections "
                          f"(those squares are {share10:.0%} of all squares)")
        self.stdout.write(f"In top-25% squares: {in_top25 / scored:.0%} of detections "
                          f"(those squares are {share25:.0%} of all squares)")
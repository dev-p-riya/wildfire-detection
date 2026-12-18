from collections import Counter

from django.core.management.base import BaseCommand

from detection.landcover import add_land_cover
from detection.models import LiveHotspot


class Command(BaseCommand):
    help = "Label the live detections with their land cover"

    def handle(self, *args, **options):
        spots = list(LiveHotspot.objects.all())
        add_land_cover(spots)
        for name, count in Counter(s.land_cover for s in spots).most_common():
            self.stdout.write(f"{name}: {count}")
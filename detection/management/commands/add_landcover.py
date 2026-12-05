from collections import Counter

from django.core.management.base import BaseCommand

from detection.landcover import add_land_cover
from detection.models import FireEvent


class Command(BaseCommand):
    help = "Label each fire event with its land cover"

    def handle(self, *args, **options):
        events = list(FireEvent.objects.all())
        add_land_cover(events)
        for name, count in Counter(e.land_cover for e in events).most_common():
            self.stdout.write(f"{name}: {count}")
from django.core.management.base import BaseCommand

from detection.analysis import rebuild_events


class Command(BaseCommand):
    help = "Group hotspots into fire events"

    def handle(self, *args, **options):
        self.stdout.write(f"{rebuild_events()} fire events")
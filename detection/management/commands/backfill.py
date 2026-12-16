from datetime import date, timedelta

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Download a long date range, 5 days at a time"

    def add_arguments(self, parser):
        parser.add_argument("start", type=date.fromisoformat)
        parser.add_argument("end", type=date.fromisoformat)
        parser.add_argument("--source", default="VIIRS_NOAA20_SP")

    def handle(self, *args, **options):
        day = options["start"]
        while day <= options["end"]:
            days = min(5, (options["end"] - day).days + 1)
            self.stdout.write(f"From {day}:")
            call_command("ingest_firms", date=day.isoformat(), days=days,
                         source=options["source"])
            day += timedelta(days=days)
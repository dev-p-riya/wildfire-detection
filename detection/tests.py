from datetime import datetime, timedelta, timezone

from django.test import TestCase

from . import analysis, firms
from .models import FireEvent, Hotspot

NOW = datetime(2026, 4, 20, 12, tzinfo=timezone.utc)
CSV = (
    "latitude,longitude,bright_ti4,acq_date,acq_time,satellite,confidence,frp,daynight\n"
    "30.1,78.8,340.5,2026-04-20,742,N20,h,12.5,D\n"
)


def spot(lat=30.1, when=NOW):
    return Hotspot(source="T", satellite="N20", latitude=lat, longitude=78.8,
                   acquired_at=when, frp=10, confidence="nominal")


class WildfireTests(TestCase):
    def test_csv_is_read_correctly(self):
        row = firms.parse_csv(CSV, "T")[0]
        self.assertEqual(row.confidence, "high")
        self.assertEqual(row.acquired_at, datetime(2026, 4, 20, 7, 42, tzinfo=timezone.utc))

    def test_grouping_uses_distance_and_time(self):
        groups = analysis.group_hotspots([
            spot(), spot(lat=30.103), spot(lat=30.5), spot(when=NOW + timedelta(days=3)),
        ])
        self.assertEqual(sorted(len(g) for g in groups), [1, 1, 2])

    def test_repeated_heat_is_flagged_static(self):
        Hotspot.objects.bulk_create([spot(when=NOW - timedelta(days=d)) for d in range(6)])
        analysis.rebuild_events()
        event = FireEvent.objects.get()
        self.assertTrue(event.possible_static_source)
        self.assertLessEqual(event.priority, 20)

    def test_dashboard_opens(self):
        response = self.client.get("/")
        self.assertContains(response, "Wildfire Detection")
import math
from datetime import timedelta

from django.db import transaction

from .models import FireEvent, Hotspot


def distance_km(a, b):
    lat1, lat2 = math.radians(a.latitude), math.radians(b.latitude)
    dlat = lat2 - lat1
    dlon = math.radians(b.longitude - a.longitude)
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def is_near(a, b):
    close_in_time = abs(a.acquired_at - b.acquired_at) <= timedelta(hours=24)
    return close_in_time and distance_km(a, b) <= 1.0


def group_hotspots(hotspots):
    groups = []
    for spot in hotspots:
        matches = [g for g in groups if any(is_near(spot, other) for other in g)]
        merged = [spot]
        for g in matches:
            merged += g
            groups.remove(g)
        groups.append(merged)
    return groups


@transaction.atomic
def rebuild_events():
    FireEvent.objects.all().delete()
    groups = group_hotspots(Hotspot.objects.all())
    for group in groups:
        event = FireEvent.objects.create(
            latitude=sum(s.latitude for s in group) / len(group),
            longitude=sum(s.longitude for s in group) / len(group),
            first_seen=min(s.acquired_at for s in group),
            last_seen=max(s.acquired_at for s in group),
            hotspot_count=len(group),
            max_frp=max(s.frp for s in group),
        )
        Hotspot.objects.filter(pk__in=[s.pk for s in group]).update(event=event)
    return len(groups)
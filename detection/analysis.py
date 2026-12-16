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
    spots = sorted(hotspots, key=lambda s: s.acquired_at)
    parent = list(range(len(spots)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(spots):
        for j in range(i + 1, len(spots)):
            if spots[j].acquired_at - a.acquired_at > timedelta(hours=24):
                break
            if is_near(a, spots[j]):
                parent[find(j)] = find(i)

    groups = {}
    for i, spot in enumerate(spots):
        groups.setdefault(find(i), []).append(spot)
    return list(groups.values())


def cell(spot):
    # A grid square roughly 500 m across
    return (round(spot.latitude / 0.005), round(spot.longitude / 0.005))


def find_static_cells(hotspots):
    days = {}
    for s in hotspots:
        days.setdefault(cell(s), set()).add(s.acquired_at.date())
    return {c for c, seen in days.items() if len(seen) >= 5}


def priority_score(group, is_static):
    heat = min(max(s.frp for s in group) / 50, 1) * 40
    size = min(len(group) / 10, 1) * 25
    confidence = sum(s.confidence == "high" for s in group) / len(group) * 20
    two_satellites = 15 if len({s.satellite for s in group}) > 1 else 0
    score = round(heat + size + confidence + two_satellites)
    return min(score, 20) if is_static else score


@transaction.atomic
def rebuild_events():
    FireEvent.objects.all().delete()
    hotspots = list(Hotspot.objects.all())
    static_cells = find_static_cells(hotspots)
    groups = group_hotspots(hotspots)
    for group in groups:
        is_static = sum(cell(s) in static_cells for s in group) > len(group) / 2
        event = FireEvent.objects.create(
            latitude=sum(s.latitude for s in group) / len(group),
            longitude=sum(s.longitude for s in group) / len(group),
            first_seen=min(s.acquired_at for s in group),
            last_seen=max(s.acquired_at for s in group),
            hotspot_count=len(group),
            max_frp=max(s.frp for s in group),
            priority=priority_score(group, is_static),
            possible_static_source=is_static,
        )
        Hotspot.objects.filter(pk__in=[s.pk for s in group]).update(event=event)
    return len(groups)
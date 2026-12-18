from datetime import date as date_type
from django.conf import settings
from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone

from .models import CellDay, FireEvent, LiveHotspot, LiveRisk, RiskScore


def dashboard(request):
    events = FireEvent.objects.order_by("-priority", "-last_seen")
    cover = request.GET.get("cover", "")
    if cover:
        events = events.filter(land_cover=cover)
    total = events.count()
    points = [
        {"id": e.pk, "lat": e.latitude, "lon": e.longitude, "count": e.hotspot_count,
         "priority": e.priority, "static": e.possible_static_source, "cover": e.land_cover}
        for e in events[:300]
    ]
    return render(request, "detection/dashboard.html",
                  {"points": points, "total": total, "shown": len(points), "top": events[:10]})


def risk_map(request):
    try:
        day = date_type.fromisoformat(request.GET["date"])
    except (KeyError, ValueError):
        # Default: the day with the most fire squares
        busiest = (CellDay.objects.filter(fire=True).values("date")
                   .annotate(n=Count("id")).order_by("-n").first())
        day = busiest["date"] if busiest else date_type(2026, 5, 20)

    ranks = {(s.cell_i, s.cell_j): s.pct for s in RiskScore.objects.filter(date=day)}
    cells = []
    for c in CellDay.objects.filter(date=day):
        if (c.cell_i, c.cell_j) in ranks:
            cells.append({"lat": c.lat, "lon": c.lon, "pct": ranks[(c.cell_i, c.cell_j)],
                          "fire": c.fire, "hotspots": c.hotspots, "cover": c.land_cover})

    fires = [c for c in cells if c["fire"]]
    high = [c for c in fires if c["pct"] >= 90]
    if fires:
        summary = (f"{day:%d %b %Y}: {len(fires)} squares had a detected fire, and "
                   f"{len(high)} of them were in the top 10% risk group.")
    else:
        summary = f"{day:%d %b %Y}: no fire detections in the scored squares."
    return render(request, "detection/risk.html", {"cells": cells, "day": day, "summary": summary})

def live_map(request):
    cover = request.GET.get("cover", "")
    spots_qs = LiveHotspot.objects.all()
    counts = list(spots_qs.values_list("land_cover").annotate(n=Count("id")).order_by("-n"))
    if cover:
        spots_qs = spots_qs.filter(land_cover=cover)
    spots = list(spots_qs)
    points = [
        {"lat": s.latitude, "lon": s.longitude, "frp": s.frp, "sat": s.satellite,
         "conf": s.confidence, "cover": s.land_cover or "not labelled",
         "when": s.acquired_at.strftime("%d %b %H:%M UTC")}
        for s in spots
    ]
    if spots:
        newest = timezone.localtime(max(s.acquired_at for s in spots))
        summary = (f"Showing {len(spots)} satellite detections. "
                   f"The newest was at {newest:%d %b %Y, %H:%M} IST.")
    else:
        summary = "No detections to show. Run: python manage.py refresh_live"
    cover_summary = " · ".join(f"{name or 'not labelled'}: {n}" for name, n in counts)
    return render(request, "detection/live.html",
                  {"points": points, "summary": summary, "cover_summary": cover_summary})



def risk_now(request):
    dates = list(LiveRisk.objects.order_by("date").values_list("date", flat=True).distinct())
    try:
        day = date_type.fromisoformat(request.GET["date"])
    except (KeyError, ValueError):
        day = dates[0] if dates else None

    cells = [
        {"lat": r.lat, "lon": r.lon, "pct": r.pct, "cover": r.land_cover,
         "temp": r.temp_max, "rh": r.rh_min, "rain7": r.rain_7d}
        for r in LiveRisk.objects.filter(date=day)
    ]
    west, south, east, north = [float(x) for x in settings.REGION_BBOX.split(",")]
    detections = [
        {"lat": h.latitude, "lon": h.longitude}
        for h in LiveHotspot.objects.filter(latitude__gte=south, latitude__lte=north,
                                            longitude__gte=west, longitude__lte=east)
    ]
    top10 = sum(1 for c in cells if c["pct"] >= 90)
    top25 = sum(1 for c in cells if 75 <= c["pct"] < 90)
    if cells:
        summary = (f"{day:%d %b %Y}: {top10} squares are in the top 10% of past risk and "
                   f"{top25} more in the top 25%. {len(detections)} satellite detections "
                   f"in this region in the last two days.")
    else:
        summary = "No risk scores yet. Run: python manage.py score_live"
    return render(request, "detection/risk_now.html",
                  {"cells": cells, "detections": detections, "dates": dates, "summary": summary})
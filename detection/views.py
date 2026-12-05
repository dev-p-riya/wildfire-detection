from django.shortcuts import render

from .models import FireEvent


def dashboard(request):
    events = FireEvent.objects.order_by("-priority", "-last_seen")
    cover = request.GET.get("cover", "")
    if cover:
        events = events.filter(land_cover=cover)
    points = [
        {"id": e.pk, "lat": e.latitude, "lon": e.longitude, "count": e.hotspot_count,
         "priority": e.priority, "static": e.possible_static_source, "cover": e.land_cover}
        for e in events
    ]
    return render(request, "detection/dashboard.html",
                  {"points": points, "total": len(points), "top": events[:10]})
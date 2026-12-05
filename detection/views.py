from django.shortcuts import render

from .models import FireEvent


def dashboard(request):
    events = FireEvent.objects.order_by("-last_seen")
    points = [
        {"id": e.pk, "lat": e.latitude, "lon": e.longitude,
         "count": e.hotspot_count, "frp": e.max_frp}
        for e in events
    ]
    return render(request, "detection/dashboard.html",
                  {"points": points, "total": len(points)})
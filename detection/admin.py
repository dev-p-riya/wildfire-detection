from django.contrib import admin

from .models import FireEvent, Hotspot


@admin.register(Hotspot)
class HotspotAdmin(admin.ModelAdmin):
    list_display = ("acquired_at", "satellite", "latitude", "longitude", "frp", "confidence", "event")
    list_filter = ("satellite", "confidence")


@admin.register(FireEvent)
class FireEventAdmin(admin.ModelAdmin):
    list_display = ("id", "latitude", "longitude", "hotspot_count", "max_frp", "last_seen")
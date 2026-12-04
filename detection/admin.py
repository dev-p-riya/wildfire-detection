from django.contrib import admin

from .models import Hotspot


@admin.register(Hotspot)
class HotspotAdmin(admin.ModelAdmin):
    list_display = ("acquired_at", "satellite", "latitude", "longitude", "frp", "confidence")
    list_filter = ("satellite", "confidence")
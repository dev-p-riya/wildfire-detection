from django.contrib import admin
from django.urls import path

from detection.views import dashboard, live_map, risk_map, risk_now

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", dashboard, name="dashboard"),
    path("risk/", risk_map, name="risk"),
    path("risk/now/", risk_now, name="risk_now"),
    path("live/", live_map, name="live"),
]
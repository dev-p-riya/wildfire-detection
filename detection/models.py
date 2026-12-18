from django.db import models


class FireEvent(models.Model):
    latitude = models.FloatField()
    longitude = models.FloatField()
    first_seen = models.DateTimeField()
    last_seen = models.DateTimeField()
    hotspot_count = models.PositiveIntegerField()
    max_frp = models.FloatField()
    priority=models.PositiveSmallIntegerField(default=0)
    possible_static_source=models.BooleanField(default=False)
    land_cover=models.CharField(max_length=20, blank=True)
    def __str__(self):
        return f"Event {self.pk}"


class Hotspot(models.Model):
    source = models.CharField(max_length=30)
    satellite = models.CharField(max_length=10)
    latitude = models.FloatField()
    longitude = models.FloatField()
    acquired_at = models.DateTimeField(db_index=True)
    brightness = models.FloatField(null=True, blank=True)
    frp = models.FloatField(default=0)
    confidence = models.CharField(max_length=10)
    daynight = models.CharField(max_length=1, blank=True)
    event = models.ForeignKey(FireEvent, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-acquired_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "latitude", "longitude", "acquired_at"],
                name="unique_detection",
            )
        ]

    def __str__(self):
        return f"{self.satellite} {self.acquired_at:%Y-%m-%d %H:%M}"


class CellDay(models.Model):
    cell_i = models.PositiveSmallIntegerField()
    cell_j = models.PositiveSmallIntegerField()
    lat = models.FloatField()
    lon = models.FloatField()
    date = models.DateField(db_index=True)
    land_cover = models.CharField(max_length=20)
    fire = models.BooleanField()
    hotspots = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["cell_i", "cell_j", "date"], name="unique_cell_day")
        ]
class WeatherDay(models.Model):
    point_i = models.PositiveSmallIntegerField()
    point_j = models.PositiveSmallIntegerField()
    date = models.DateField(db_index=True)
    temp_max = models.FloatField(null=True)
    rh_min = models.FloatField(null=True)
    wind_max = models.FloatField(null=True)
    rain = models.FloatField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["point_i", "point_j", "date"], name="unique_weather_day")
        ]
class RiskScore(models.Model):
    cell_i = models.PositiveSmallIntegerField()
    cell_j = models.PositiveSmallIntegerField()
    date = models.DateField(db_index=True)
    pct = models.FloatField()  # risk rank 0-100 within its year; not a probability

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["cell_i", "cell_j", "date"], name="unique_risk_score")
        ]

class LiveHotspot(models.Model):
    source = models.CharField(max_length=30)
    satellite = models.CharField(max_length=10)
    latitude = models.FloatField()
    longitude = models.FloatField()
    acquired_at = models.DateTimeField()
    frp = models.FloatField(default=0)
    confidence = models.CharField(max_length=10)
    land_cover = models.CharField(max_length=20, blank=True)

class LiveRisk(models.Model):
    cell_i = models.PositiveSmallIntegerField()
    cell_j = models.PositiveSmallIntegerField()
    lat = models.FloatField()
    lon = models.FloatField()
    land_cover = models.CharField(max_length=20)
    date = models.DateField(db_index=True)
    pct = models.FloatField()
    temp_max = models.FloatField(null=True)
    rh_min = models.FloatField(null=True)
    rain_7d = models.FloatField(null=True)
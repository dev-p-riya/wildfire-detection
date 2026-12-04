from django.db import models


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
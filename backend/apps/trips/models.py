from django.conf import settings
from django.db import models


class Trip(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SCHEDULED = "scheduled", "Scheduled"
        FAILED = "failed", "Failed"

    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trips"
    )

    # Raw text inputs from the driver
    current_location = models.CharField(max_length=255)
    pickup_location = models.CharField(max_length=255)
    dropoff_location = models.CharField(max_length=255)
    current_cycle_used_hrs = models.FloatField(help_text="Hours already used in the 70-hr/8-day cycle")

    # Resolved geocoding (lat/lng)
    current_lat = models.FloatField(null=True, blank=True)
    current_lng = models.FloatField(null=True, blank=True)
    pickup_lat = models.FloatField(null=True, blank=True)
    pickup_lng = models.FloatField(null=True, blank=True)
    dropoff_lat = models.FloatField(null=True, blank=True)
    dropoff_lng = models.FloatField(null=True, blank=True)

    # Route results
    route_geometry = models.JSONField(null=True, blank=True, help_text="GeoJSON LineString coordinates")
    total_distance_miles = models.FloatField(null=True, blank=True)
    total_drive_duration_hours = models.FloatField(null=True, blank=True)
    route_is_approximate = models.BooleanField(
        default=False,
        help_text="True if the free routing API was unavailable and a straight-line estimate was used instead.",
    )
    stops = models.JSONField(default=list, blank=True, help_text="Ordered list of stop markers for the map")

    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Trip #{self.id}: {self.pickup_location} -> {self.dropoff_location} ({self.driver})"

from django.db import models


class DailyLog(models.Model):
    trip = models.ForeignKey("trips.Trip", on_delete=models.CASCADE, related_name="daily_logs")
    date = models.DateField()
    day_index = models.PositiveIntegerField(default=1)

    segments = models.JSONField(default=list)
    totals = models.JSONField(default=dict)
    remarks = models.JSONField(default=list)

    total_miles_today = models.FloatField(default=0.0)
    cycle_used_at_end = models.FloatField(default=0.0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "day_index"]
        unique_together = ("trip", "date")

    def __str__(self):
        return f"Log {self.date} — Trip #{self.trip_id}"

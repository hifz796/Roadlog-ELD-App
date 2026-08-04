from django.contrib import admin

from .models import Trip


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ("id", "driver", "pickup_location", "dropoff_location", "status", "total_distance_miles", "created_at")
    list_filter = ("status",)
    search_fields = ("driver__username", "pickup_location", "dropoff_location")

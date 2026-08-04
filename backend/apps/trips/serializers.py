from rest_framework import serializers

from apps.hos_engine.validators import validate_cycle_hours, validate_location_text
from .models import Trip


class TripCreateSerializer(serializers.ModelSerializer):
    current_location = serializers.CharField()
    pickup_location = serializers.CharField()
    dropoff_location = serializers.CharField()
    current_cycle_used_hrs = serializers.FloatField()

    class Meta:
        model = Trip
        fields = ["current_location", "pickup_location", "dropoff_location", "current_cycle_used_hrs"]

    def validate_current_location(self, value):
        return validate_location_text(value, "current_location")

    def validate_pickup_location(self, value):
        return validate_location_text(value, "pickup_location")

    def validate_dropoff_location(self, value):
        return validate_location_text(value, "dropoff_location")

    def validate_current_cycle_used_hrs(self, value):
        return validate_cycle_hours(value)


class TripSerializer(serializers.ModelSerializer):
    driver_name = serializers.SerializerMethodField()
    daily_log_ids = serializers.SerializerMethodField()

    class Meta:
        model = Trip
        fields = [
            "id",
            "driver",
            "driver_name",
            "current_location",
            "pickup_location",
            "dropoff_location",
            "current_cycle_used_hrs",
            "current_lat",
            "current_lng",
            "pickup_lat",
            "pickup_lng",
            "dropoff_lat",
            "dropoff_lng",
            "route_geometry",
            "total_distance_miles",
            "total_drive_duration_hours",
            "route_is_approximate",
            "stops",
            "status",
            "error_message",
            "created_at",
            "daily_log_ids",
        ]
        read_only_fields = fields

    def get_driver_name(self, obj):
        return obj.driver.get_full_name() or obj.driver.username

    def get_daily_log_ids(self, obj):
        return list(obj.daily_logs.order_by("day_index").values_list("id", flat=True))

from rest_framework import serializers

from .models import DailyLog
from .services.grid_renderer import render_log_svg


class DailyLogSerializer(serializers.ModelSerializer):
    svg = serializers.SerializerMethodField()

    class Meta:
        model = DailyLog
        fields = [
            "id",
            "trip",
            "date",
            "day_index",
            "segments",
            "totals",
            "remarks",
            "total_miles_today",
            "cycle_used_at_end",
            "svg",
        ]

    def get_svg(self, obj):
        trip = obj.trip
        driver = trip.driver
        profile = getattr(driver, "driver_profile", None)
        meta = {
            "driver_name": driver.get_full_name() or driver.username,
            "carrier_name": getattr(profile, "carrier_name", "") or "—",
            "main_office_address": getattr(profile, "main_office_address", ""),
            "truck_number": getattr(profile, "truck_number", "") or "—",
            "trailer_number": getattr(profile, "trailer_number", "") or "—",
            "total_miles_today": obj.total_miles_today,
            "from_location": trip.current_location,
            "to_location": trip.dropoff_location,
            "day_index": obj.day_index,
            "day_count": trip.daily_logs.count(),
        }
        day = {
            "date": obj.date,
            "segments": obj.segments,
            "totals": obj.totals,
            "remarks": obj.remarks,
            "cycle_used_at_end": obj.cycle_used_at_end,
        }
        return render_log_svg(day, meta)

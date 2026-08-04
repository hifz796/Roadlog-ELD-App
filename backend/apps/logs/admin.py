from django.contrib import admin

from .models import DailyLog


@admin.register(DailyLog)
class DailyLogAdmin(admin.ModelAdmin):
    list_display = ("trip", "date", "day_index", "total_miles_today", "cycle_used_at_end")
    list_filter = ("date",)

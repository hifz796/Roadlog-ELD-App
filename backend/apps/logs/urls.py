from django.urls import path

from .views import TripDailyLogsView, DailyLogDetailView

urlpatterns = [
    path("trip/<int:trip_id>/", TripDailyLogsView.as_view(), name="trip_daily_logs"),
    path("<int:pk>/", DailyLogDetailView.as_view(), name="daily_log_detail"),
]

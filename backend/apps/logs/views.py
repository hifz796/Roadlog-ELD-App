from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied

from apps.trips.models import Trip
from .models import DailyLog
from .serializers import DailyLogSerializer


class TripDailyLogsView(generics.ListAPIView):
    """GET /api/logs/trip/<trip_id>/  -- all daily log sheets for one trip."""

    serializer_class = DailyLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        trip = get_object_or_404(Trip, pk=self.kwargs["trip_id"])
        user = self.request.user
        if user.role != "admin" and trip.driver_id != user.id:
            raise PermissionDenied("You may only view logs for your own trips.")
        return trip.daily_logs.all().order_by("day_index")


class DailyLogDetailView(generics.RetrieveAPIView):
    serializer_class = DailyLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = DailyLog.objects.all()

    def get_object(self):
        obj = super().get_object()
        user = self.request.user
        if user.role != "admin" and obj.trip.driver_id != user.id:
            raise PermissionDenied("You may only view logs for your own trips.")
        return obj

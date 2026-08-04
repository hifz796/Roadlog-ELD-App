from datetime import datetime

from django.db import transaction
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin
from apps.core.exceptions import HOSViolation, InputValidationError
from apps.hos_engine import day_split
from apps.hos_engine.rules import RuleViolation
from apps.hos_engine.scheduler import schedule_trip
from apps.logs.models import DailyLog
from .models import Trip
from .serializers import TripCreateSerializer, TripSerializer
from .services import geocoding, routing


class TripListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        return TripCreateSerializer if self.request.method == "POST" else TripSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role == "admin":
            return Trip.objects.select_related("driver").all()
        return Trip.objects.filter(driver=user)

    def create(self, request, *args, **kwargs):
        serializer = TripCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        trip = Trip.objects.create(
            driver=request.user,
            current_location=data["current_location"],
            pickup_location=data["pickup_location"],
            dropoff_location=data["dropoff_location"],
            current_cycle_used_hrs=data["current_cycle_used_hrs"],
            status=Trip.Status.PENDING,
        )

        try:
            _build_trip(trip)
        except (InputValidationError, HOSViolation, RuleViolation) as exc:
            trip.status = Trip.Status.FAILED
            trip.error_message = getattr(exc, "message", str(exc))
            trip.save(update_fields=["status", "error_message"])
            code = getattr(exc, "code", "trip_scheduling_failed")
            return Response(
                {"error": {"code": code, "message": trip.error_message}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        return Response(TripSerializer(trip).data, status=status.HTTP_201_CREATED)


class TripDetailView(generics.RetrieveAPIView):
    serializer_class = TripSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Trip.objects.all()

    def get_object(self):
        obj = super().get_object()
        user = self.request.user
        if user.role != "admin" and obj.driver_id != user.id:
            raise PermissionDenied("You may only view your own trips.")
        return obj


class AdminTripListView(generics.ListAPIView):
    """Admin panel: every trip, from every driver."""

    serializer_class = TripSerializer
    permission_classes = [IsAdmin]
    queryset = Trip.objects.select_related("driver").all()


class AdminDriverTripsView(generics.ListAPIView):
    """Admin panel: all trips (and by extension, logs) for one specific driver."""

    serializer_class = TripSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        return Trip.objects.filter(driver_id=self.kwargs["driver_id"]).select_related("driver")


@transaction.atomic
def _build_trip(trip: Trip):
    # 1. Geocode all three locations
    cur_lat, cur_lng, _ = geocoding.geocode(trip.current_location, "current_location")
    pu_lat, pu_lng, _ = geocoding.geocode(trip.pickup_location, "pickup_location")
    do_lat, do_lng, _ = geocoding.geocode(trip.dropoff_location, "dropoff_location")

    trip.current_lat, trip.current_lng = cur_lat, cur_lng
    trip.pickup_lat, trip.pickup_lng = pu_lat, pu_lng
    trip.dropoff_lat, trip.dropoff_lng = do_lat, do_lng

    # 2. Route: current -> pickup -> dropoff (falls back to a straight-line
    #    estimate if the free OSRM demo server is unavailable)
    route = routing.get_route_with_fallback([(cur_lat, cur_lng), (pu_lat, pu_lng), (do_lat, do_lng)])
    leg1, leg2 = route["legs"][0], route["legs"][1]

    trip.route_geometry = route["geometry"]
    trip.total_distance_miles = round(route["distance_miles"], 2)
    trip.total_drive_duration_hours = round(route["duration_hours"], 2)
    trip.route_is_approximate = route.get("approximate", False)

    # 3. Run the HOS scheduling engine
    start_time = datetime.now().replace(hour=6, minute=0, second=0, microsecond=0)
    segments = schedule_trip(
        leg1_miles=leg1["distance_miles"],
        leg2_miles=leg2["distance_miles"],
        total_duration_hours=route["duration_hours"],
        total_distance_miles=route["distance_miles"],
        current_cycle_used_hrs=trip.current_cycle_used_hrs,
        pickup_location=trip.pickup_location,
        dropoff_location=trip.dropoff_location,
        start_time=start_time,
    )

    # 4. Build map stop markers (pickup, dropoff, fuel stops, rest/reset stops)
    stops = [
        {"type": "current", "label": "Current location", "lat": cur_lat, "lng": cur_lng},
        {"type": "pickup", "label": f"Pickup: {trip.pickup_location}", "lat": pu_lat, "lng": pu_lng},
        {"type": "dropoff", "label": f"Drop-off: {trip.dropoff_location}", "lat": do_lat, "lng": do_lng},
    ]
    cumulative_miles = 0.0
    avg_mph = (route["distance_miles"] / route["duration_hours"]) if route["duration_hours"] else 55
    for seg in segments:
        if seg.status == "DRIVING":
            cumulative_miles += seg.hours * avg_mph
        elif "Fuel" in seg.label or "restart" in seg.label.lower() or "reset" in seg.label.lower() or "break" in seg.label.lower():
            point = routing.interpolate_point_at_distance(route["geometry"], min(cumulative_miles, route["distance_miles"]))
            if point:
                stops.append(
                    {
                        "type": "fuel" if "Fuel" in seg.label else "rest",
                        "label": seg.label,
                        "lat": point[0],
                        "lng": point[1],
                        "time": seg.start.isoformat(),
                        "duration_hours": round(seg.hours, 2),
                    }
                )
    trip.stops = stops

    # 5. Split the schedule into calendar-day log sheets and persist them
    days = day_split.split_into_days(segments)
    trip.status = Trip.Status.SCHEDULED
    trip.save()

    DailyLog.objects.filter(trip=trip).delete()
    avg_mph_final = avg_mph
    for idx, day in enumerate(days, start=1):
        miles_today = sum(
            s["hours"] * avg_mph_final for s in day["segments"] if s["status"] == "DRIVING"
        )
        DailyLog.objects.create(
            trip=trip,
            date=day["date"],
            day_index=idx,
            segments=day["segments"],
            totals=day["totals"],
            remarks=day["remarks"],
            total_miles_today=round(miles_today, 1),
            cycle_used_at_end=day.get("cycle_used_at_end", 0.0),
        )

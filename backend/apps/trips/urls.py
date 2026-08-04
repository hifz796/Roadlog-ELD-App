from django.urls import path

from .views import (
    TripListCreateView,
    TripDetailView,
    AdminTripListView,
    AdminDriverTripsView,
)

urlpatterns = [
    path("", TripListCreateView.as_view(), name="trip_list_create"),
    path("<int:pk>/", TripDetailView.as_view(), name="trip_detail"),
    path("admin/all/", AdminTripListView.as_view(), name="admin_trip_list"),
    path("admin/driver/<int:driver_id>/", AdminDriverTripsView.as_view(), name="admin_driver_trips"),
]

"""
Free routing via the public OSRM demo server (router.project-osrm.org).
Returns distance (converted to miles), duration (converted to hours), and
the route geometry as a GeoJSON-style list of [lng, lat] coordinate pairs
for drawing on the Leaflet map.
"""
import logging
import time

import requests
from django.conf import settings

from apps.core.exceptions import InputValidationError

logger = logging.getLogger(__name__)

METERS_PER_MILE = 1609.344
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = 1.2


class RoutingError(InputValidationError):
    pass


def get_route(waypoints: list[tuple[float, float]]) -> dict:
    """
    waypoints: ordered list of (lat, lng) tuples, e.g.
      [current, pickup, dropoff]
    Returns: {
      "distance_miles": float,
      "duration_hours": float,
      "geometry": [[lng, lat], ...],
      "legs": [{"distance_miles":..., "duration_hours":...}, ...]
    }
    """
    coord_str = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
    url = f"{settings.OSRM_BASE_URL}/route/v1/driving/{coord_str}"
    params = {"overview": "full", "geometries": "geojson", "steps": "false"}

    data = None
    last_exc: Exception | None = None
    last_status: int | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            resp = requests.get(url, params=params, timeout=(5, 20))
            last_status = resp.status_code

            if resp.status_code == 200:
                data = resp.json()
                break

            if resp.status_code == 429 or resp.status_code >= 500:
                logger.warning("OSRM returned %s (attempt %s/%s)", resp.status_code, attempt, MAX_ATTEMPTS)
                time.sleep(BACKOFF_SECONDS * attempt)
                continue

            logger.error("OSRM rejected request: HTTP %s — %s", resp.status_code, resp.text[:300])
            raise RoutingError(
                "routing_service_rejected",
                f"The routing service rejected the request (HTTP {resp.status_code}). See backend logs for details.",
            )

        except requests.Timeout as exc:
            last_exc = exc
            logger.warning("OSRM timeout (attempt %s/%s)", attempt, MAX_ATTEMPTS)
            time.sleep(BACKOFF_SECONDS * attempt)
        except requests.ConnectionError as exc:
            last_exc = exc
            logger.warning("OSRM connection error (attempt %s/%s): %s", attempt, MAX_ATTEMPTS, exc)
            time.sleep(BACKOFF_SECONDS * attempt)
        except RoutingError:
            raise
        except requests.RequestException as exc:
            last_exc = exc
            break

    if data is None:
        logger.error("Routing failed after %s attempts: %s (last status=%s)", MAX_ATTEMPTS, last_exc, last_status)
        raise RoutingError(
            "routing_service_unavailable",
            "Could not reach the routing service to compute the route. "
            "If this keeps happening, check that the backend container has outbound "
            "internet access to router.project-osrm.org (see the troubleshooting guide).",
        ) from last_exc

    if data.get("code") != "Ok" or not data.get("routes"):
        raise RoutingError(
            "route_not_found", "No drivable route could be found between the given locations."
        )

    route = data["routes"][0]
    legs = [
        {
            "distance_miles": leg["distance"] / METERS_PER_MILE,
            "duration_hours": leg["duration"] / 3600.0,
        }
        for leg in route["legs"]
    ]

    return {
        "distance_miles": route["distance"] / METERS_PER_MILE,
        "duration_hours": route["duration"] / 3600.0,
        "geometry": route["geometry"]["coordinates"],  # [[lng, lat], ...]
        "legs": legs,
        "approximate": False,
    }


# Real roads are never perfectly straight; this inflates the haversine
# (great-circle) distance to roughly approximate real driving distance
# when the free routing API is unavailable.
FALLBACK_ROAD_INFLATION = 1.25


def straight_line_route(waypoints: list[tuple[float, float]]) -> dict:
    """
    A dependency-free fallback used when OSRM can't be reached or returns no
    route: draws straight lines between the given waypoints and estimates
    distance/duration from great-circle distance. Less accurate than real
    routing, but keeps the app functional (map + HOS schedule) instead of
    failing the whole trip when the free routing API has an outage.
    """
    legs = []
    total_miles = 0.0
    for i in range(len(waypoints) - 1):
        lat1, lng1 = waypoints[i]
        lat2, lng2 = waypoints[i + 1]
        miles = _haversine_miles(lat1, lng1, lat2, lng2) * FALLBACK_ROAD_INFLATION
        hours = miles / settings.AVERAGE_DRIVING_SPEED_MPH
        legs.append({"distance_miles": miles, "duration_hours": hours})
        total_miles += miles

    return {
        "distance_miles": total_miles,
        "duration_hours": total_miles / settings.AVERAGE_DRIVING_SPEED_MPH,
        "geometry": [[lng, lat] for lat, lng in waypoints],
        "legs": legs,
        "approximate": True,
    }


def get_route_with_fallback(waypoints: list[tuple[float, float]]) -> dict:
    """
    Preferred entry point for the trips view: tries real OSRM routing first,
    and transparently falls back to a straight-line estimate if the free
    routing API is down, rate-limited, or rejects the request — so a
    third-party outage never blocks trip creation outright.
    """
    try:
        return get_route(waypoints)
    except RoutingError as exc:
        logger.warning("OSRM routing unavailable, falling back to straight-line estimate: %s", exc)
        return straight_line_route(waypoints)


def _haversine_miles(lat1, lng1, lat2, lng2) -> float:
    from math import radians, sin, cos, sqrt, atan2

    r = 3958.8  # earth radius in miles
    dlat, dlng = radians(lat2 - lat1), radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return 2 * r * atan2(sqrt(a), sqrt(1 - a))


def interpolate_point_at_distance(geometry: list, target_miles: float) -> tuple[float, float] | None:
    """geometry: [[lng, lat], ...]. Returns (lat, lng) at the given cumulative
    distance along the polyline, or None if target_miles exceeds the route."""
    cumulative = 0.0
    for i in range(len(geometry) - 1):
        lng1, lat1 = geometry[i]
        lng2, lat2 = geometry[i + 1]
        seg_len = _haversine_miles(lat1, lng1, lat2, lng2)
        if cumulative + seg_len >= target_miles:
            remaining = target_miles - cumulative
            frac = (remaining / seg_len) if seg_len > 0 else 0
            lat = lat1 + (lat2 - lat1) * frac
            lng = lng1 + (lng2 - lng1) * frac
            return lat, lng
        cumulative += seg_len
    return None

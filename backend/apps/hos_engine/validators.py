"""
Stage-1 domain validators for trip inputs. These run inside the trip
serializer (defense in depth alongside InputValidationMiddleware) and
check business-meaningful constraints, not just JSON shape.
"""
from apps.core.exceptions import InputValidationError


def validate_cycle_hours(value: float) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise InputValidationError(
            "invalid_type", "current_cycle_used_hrs must be a number.", field="current_cycle_used_hrs"
        )
    if value < 0 or value > 70:
        raise InputValidationError(
            "out_of_range",
            "current_cycle_used_hrs must be between 0 and 70 (hours already used in the 70-hr/8-day cycle).",
            field="current_cycle_used_hrs",
        )
    return float(value)


def validate_location_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise InputValidationError("invalid_type", f"{field_name} must be text.", field=field_name)
    cleaned = value.strip()
    if len(cleaned) < 2:
        raise InputValidationError(
            "too_short", f"{field_name} must be a valid address or place name.", field=field_name
        )
    return cleaned


def validate_coordinates(lat: float, lng: float, field_name: str):
    try:
        lat = float(lat)
        lng = float(lng)
    except (TypeError, ValueError):
        raise InputValidationError("invalid_type", f"{field_name} coordinates must be numeric.", field=field_name)
    if not (-90 <= lat <= 90):
        raise InputValidationError("out_of_range", f"{field_name} latitude must be between -90 and 90.", field=field_name)
    if not (-180 <= lng <= 180):
        raise InputValidationError("out_of_range", f"{field_name} longitude must be between -180 and 180.", field=field_name)
    return lat, lng

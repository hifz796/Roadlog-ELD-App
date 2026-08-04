"""
InputValidationMiddleware
--------------------------
Server-side, request-level gate that runs BEFORE any view/serializer logic.
It performs cheap, universal checks (valid JSON, correct primitive types,
sane numeric ranges/units) on registered endpoints so malformed data never
reaches the HOS rule engine. This is layer 1 of the two-stage validation
pipeline described in the architecture:

    1) InputValidationMiddleware (this file)  -> type/unit/shape checks
    2) apps.hos_engine.rules / scheduler       -> HOS legality checks

Only requests whose path matches a registered schema are inspected; all
other traffic (admin, auth token refresh, etc.) passes through untouched.
"""
import json
from django.http import JsonResponse

# path -> { field: {type, required, min, max, unit} }
TRIP_CREATE_SCHEMA = {
    "current_location": {"type": str, "required": True, "min_len": 2},
    "pickup_location": {"type": str, "required": True, "min_len": 2},
    "dropoff_location": {"type": str, "required": True, "min_len": 2},
    "current_cycle_used_hrs": {
        "type": (int, float),
        "required": True,
        "min": 0,
        "max": 70,
        "unit": "hours",
    },
}

VALIDATED_ROUTES = {
    ("POST", "/api/trips/"): TRIP_CREATE_SCHEMA,
}


class InputValidationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        route_key = (request.method, request.path)
        schema = VALIDATED_ROUTES.get(route_key)
        if schema and request.body:
            error = self._validate(request, schema)
            if error:
                return JsonResponse(
                    {"error": {"code": "invalid_input", "message": error}}, status=400
                )
        return self.get_response(request)

    @staticmethod
    def _validate(request, schema):
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return "Request body must be valid JSON."

        if not isinstance(payload, dict):
            return "Request body must be a JSON object."

        for field, rule in schema.items():
            value = payload.get(field)

            if rule.get("required") and (value is None or value == ""):
                return f"'{field}' is required."

            if value is None:
                continue

            expected_type = rule["type"]
            # bool is a subclass of int in Python -> explicitly reject it for numeric fields
            if expected_type in ((int, float), int, float) and isinstance(value, bool):
                return f"'{field}' must be a number, not a boolean."

            if not isinstance(value, expected_type):
                type_name = (
                    " or ".join(t.__name__ for t in expected_type)
                    if isinstance(expected_type, tuple)
                    else expected_type.__name__
                )
                return f"'{field}' must be of type {type_name}."

            if isinstance(value, str) and "min_len" in rule and len(value.strip()) < rule["min_len"]:
                return f"'{field}' must be at least {rule['min_len']} characters."

            if isinstance(value, (int, float)):
                if "min" in rule and value < rule["min"]:
                    unit = rule.get("unit", "")
                    return f"'{field}' must be >= {rule['min']} {unit}.".strip()
                if "max" in rule and value > rule["max"]:
                    unit = rule.get("unit", "")
                    return f"'{field}' must be <= {rule['max']} {unit}.".strip()

        return None

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


class HOSViolation(Exception):
    """Raised by the hos_engine when a trip cannot be scheduled without
    breaking a federal Hours-of-Service rule."""

    def __init__(self, code: str, message: str, detail: dict | None = None):
        self.code = code
        self.message = message
        self.detail = detail or {}
        super().__init__(message)


class InputValidationError(Exception):
    """Raised for malformed/incorrectly-typed request payloads."""

    def __init__(self, code: str, message: str, field: str | None = None):
        self.code = code
        self.message = message
        self.field = field
        super().__init__(message)


def standard_exception_handler(exc, context):
    """Ensures every error returned by the API follows one shape:
    { "error": { "code": ..., "message": ..., "field": ..., "detail": ... } }
    """
    if isinstance(exc, HOSViolation):
        return Response(
            {"error": {"code": exc.code, "message": exc.message, "detail": exc.detail}},
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    if isinstance(exc, InputValidationError):
        return Response(
            {"error": {"code": exc.code, "message": exc.message, "field": exc.field}},
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            "error": {
                "code": getattr(exc, "default_code", "error"),
                "message": str(response.data),
                "detail": response.data,
            }
        }
    return response

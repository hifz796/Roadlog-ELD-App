"""
Free geocoding via OpenStreetMap's Nominatim public API.
No API key required. Respect Nominatim's usage policy: identify with a
descriptive User-Agent + Referer, keep request volume low (one lookup per
trip field), and back off briefly on transient failures/rate limits.
"""
import logging
import time

import requests
from django.conf import settings

from apps.core.exceptions import InputValidationError

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "eld-trip-log-app/1.0 (+https://github.com/your-org/roadlog-eld)",
    "Referer": "https://github.com/your-org/roadlog-eld",
    "Accept": "application/json",
}

MAX_ATTEMPTS = 3
BACKOFF_SECONDS = 1.2


class GeocodingError(InputValidationError):
    pass


def geocode(address: str, field_name: str = "location") -> tuple[float, float, str]:
    """Returns (lat, lng, display_name) for a free-text address/place name."""
    url = f"{settings.NOMINATIM_BASE_URL}/search"
    params = {"q": address, "format": "json", "limit": 1}

    last_exc: Exception | None = None
    last_status: int | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=(5, 15))
            last_status = resp.status_code

            if resp.status_code == 200:
                results = resp.json()
                if not results:
                    raise GeocodingError(
                        "location_not_found",
                        f"Could not find a location matching '{address}'. Try a more specific address.",
                        field=field_name,
                    )
                top = results[0]
                return float(top["lat"]), float(top["lon"]), top.get("display_name", address)

            if resp.status_code == 429 or resp.status_code >= 500:
                # Transient — worth a retry with backoff.
                logger.warning(
                    "Nominatim returned %s for '%s' (attempt %s/%s)",
                    resp.status_code, address, attempt, MAX_ATTEMPTS,
                )
                time.sleep(BACKOFF_SECONDS * attempt)
                continue

            # Non-retryable HTTP error (e.g. 400, 403) — fail fast with the real cause.
            logger.error("Nominatim rejected request for '%s': HTTP %s — %s", address, resp.status_code, resp.text[:300])
            raise GeocodingError(
                "geocoding_service_rejected",
                f"The geocoding service rejected the request for '{address}' (HTTP {resp.status_code}). "
                "This is usually a Nominatim usage-policy block, not a code bug — see the backend logs for details.",
                field=field_name,
            )

        except requests.Timeout as exc:
            last_exc = exc
            logger.warning("Nominatim timeout for '%s' (attempt %s/%s)", address, attempt, MAX_ATTEMPTS)
            time.sleep(BACKOFF_SECONDS * attempt)
        except requests.ConnectionError as exc:
            last_exc = exc
            logger.warning("Nominatim connection error for '%s' (attempt %s/%s): %s", address, attempt, MAX_ATTEMPTS, exc)
            time.sleep(BACKOFF_SECONDS * attempt)
        except GeocodingError:
            raise
        except requests.RequestException as exc:
            last_exc = exc
            break

    logger.error("Geocoding failed for '%s' after %s attempts: %s (last status=%s)", address, MAX_ATTEMPTS, last_exc, last_status)
    raise GeocodingError(
        "geocoding_service_unavailable",
        f"Could not reach the geocoding service to resolve '{address}'. "
        "If this keeps happening, check that the backend container has outbound "
        "internet access to nominatim.openstreetmap.org (see the troubleshooting guide).",
        field=field_name,
    ) from last_exc

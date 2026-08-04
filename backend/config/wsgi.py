import logging
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()

logger = logging.getLogger(__name__)

# Belt-and-suspenders: also run migrations here, at WSGI import time.
# This guarantees migrations run inside the actual gunicorn process on
# every boot, regardless of whether the container's start command
# (entrypoint.sh / Dockerfile CMD) is the one actually executed on the
# host platform — safe/idempotent, since Django's migrate is a no-op if
# everything is already applied.
try:
    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=1)
except Exception:
    logger.exception("Startup migrate failed")

# Same reasoning: auto-create/sync the admin account here too, driven by
# env vars. Safe to leave set permanently — create_admin upserts rather
# than erroring if the account already exists.
_admin_username = (os.environ.get("ADMIN_USERNAME") or "").strip()
_admin_email = (os.environ.get("ADMIN_EMAIL") or "").strip()
_admin_password = (os.environ.get("ADMIN_PASSWORD") or "").strip()
if _admin_username and _admin_email and _admin_password:
    logger.info("Startup admin check: username=%r email=%r", _admin_username, _admin_email)
    try:
        call_command(
            "create_admin",
            username=_admin_username,
            email=_admin_email,
            password=_admin_password,
            first_name=(os.environ.get("ADMIN_FIRST_NAME") or "").strip(),
            last_name=(os.environ.get("ADMIN_LAST_NAME") or "").strip(),
            if_not_exists=True,
        )
    except Exception:
        logger.exception("Startup admin creation failed")

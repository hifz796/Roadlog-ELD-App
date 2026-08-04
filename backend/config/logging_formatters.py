"""
A dependency-free JSON log formatter, so production logs (captured by
Render/Docker from stdout) can be parsed by log aggregators that expect
structured JSON, while local/dev logs stay human-readable (see the
'verbose' formatter in settings.LOGGING).

Toggle via the LOG_FORMAT env var: "verbose" (default) or "json".
"""
import json
import logging
import traceback


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
        }

        if record.exc_info:
            payload["exception"] = "".join(traceback.format_exception(*record.exc_info))

        # Allow ad-hoc structured fields via logger.info("...", extra={"trip_id": 123})
        reserved = logging.makeLogRecord({}).__dict__.keys()
        for key, value in record.__dict__.items():
            if key not in reserved and key not in payload:
                try:
                    json.dumps(value)  # only include JSON-serializable extras
                    payload[key] = value
                except TypeError:
                    payload[key] = repr(value)

        return json.dumps(payload, default=str)

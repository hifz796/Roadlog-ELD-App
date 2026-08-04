"""
Slices a continuous list of hos_engine.scheduler.Segment objects (which may
span many real days) into one record per calendar day, matching the FMCSA
"Driver's Daily Log" 24-hour grid. A segment that crosses midnight is split
at the boundary so each day's grid always sums to exactly 24 hours.
"""
from datetime import datetime, timedelta

from . import rules


def _day_boundaries(dt: datetime):
    start = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def split_into_days(segments) -> list[dict]:
    days: dict = {}
    order: list = []

    for seg in segments:
        cursor = seg.start
        while cursor < seg.end:
            day_start, day_end = _day_boundaries(cursor)
            piece_end = min(seg.end, day_end)
            hours = (piece_end - cursor).total_seconds() / 3600.0
            end_hour = 24.0 if piece_end == day_end else piece_end.hour + piece_end.minute / 60.0

            key = day_start.date()
            if key not in days:
                days[key] = {
                    "date": key,
                    "segments": [],
                    "totals": {
                        rules.OFF_DUTY: 0.0,
                        rules.SLEEPER_BERTH: 0.0,
                        rules.DRIVING: 0.0,
                        rules.ON_DUTY_NOT_DRIVING: 0.0,
                    },
                    "remarks": [],
                }
                order.append(key)

            days[key]["segments"].append(
                {
                    "status": seg.status,
                    "start": cursor.isoformat(),
                    "end": piece_end.isoformat(),
                    "start_hour": cursor.hour + cursor.minute / 60.0,
                    "end_hour": end_hour,
                    "hours": round(hours, 4),
                    "label": seg.label,
                }
            )
            days[key]["totals"][seg.status] = round(days[key]["totals"][seg.status] + hours, 4)
            days[key]["cycle_used_at_end"] = round(seg.cycle_used_after, 4)

            # Record a remark at the START of each real (non-split-artifact) segment
            if cursor == seg.start:
                days[key]["remarks"].append(
                    {"time": cursor.strftime("%H:%M"), "label": seg.label, "status": seg.status}
                )

            cursor = piece_end

    return [days[k] for k in order]

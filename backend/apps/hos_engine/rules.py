"""
Pure, side-effect-free implementations of the Hours-of-Service rules this
app enforces (property-carrying CMV driver, 70-hr/8-day cycle, no adverse
driving conditions exception used). Every constant traces back to a
specific section of 49 CFR part 395, referenced in the FMCSA "Interstate
Truck Driver's Guide to Hours of Service" (April 2022):

  - 11-hour driving limit .......... § 395.3(a)(3)
  - 14-hour on-duty window ......... § 395.3(a)(2)
  - 30-minute break after 8 cumulative driving hours .. § 395.3(a)(3)(ii)
  - 70-hour / 8-day on-duty limit .. § 395.3(b)
  - 34-hour restart ................ § 395.3(c)(1)-(2)
  - 10 consecutive hours off duty required to reset 11/14-hr clocks

These functions are intentionally stateless: the stateful simulation lives
in scheduler.py, which calls into these helpers at each decision point.
"""
from django.conf import settings

DRIVING = "DRIVING"
ON_DUTY_NOT_DRIVING = "ON_DUTY_NOT_DRIVING"
OFF_DUTY = "OFF_DUTY"
SLEEPER_BERTH = "SLEEPER_BERTH"

ON_DUTY_STATUSES = {DRIVING, ON_DUTY_NOT_DRIVING}
RESET_STATUSES = {OFF_DUTY, SLEEPER_BERTH}


def daily_driving_limit_hours() -> float:
    return settings.HOS_DAILY_DRIVING_LIMIT_HOURS  # 11


def daily_window_hours() -> float:
    return settings.HOS_DAILY_WINDOW_HOURS  # 14


def break_trigger_hours() -> float:
    return settings.HOS_BREAK_TRIGGER_HOURS  # 8 cumulative driving hours


def break_minutes() -> float:
    return settings.HOS_BREAK_MINUTES  # 30


def min_off_duty_hours() -> float:
    return settings.HOS_MIN_OFF_DUTY_HOURS  # 10 consecutive hours


def restart_hours() -> float:
    return settings.HOS_RESTART_HOURS  # 34 consecutive hours


def cycle_limit_hours() -> float:
    return settings.HOS_CYCLE_LIMIT_HOURS  # 70


def cycle_days() -> int:
    return settings.HOS_CYCLE_DAYS  # 8


def fuel_interval_miles() -> float:
    return settings.HOS_FUEL_INTERVAL_MILES  # 1000


def fuel_stop_minutes() -> float:
    return settings.HOS_FUEL_STOP_MINUTES  # 30


def pickup_dropoff_hours() -> float:
    return settings.HOS_PICKUP_DROPOFF_HOURS  # 1


def needs_30_min_break(cumulative_drive_hours_since_break: float) -> bool:
    """True once the driver has accumulated >= 8 hours of driving since
    their last qualifying break (or start of shift)."""
    return cumulative_drive_hours_since_break >= break_trigger_hours()


def cycle_hours_available(cycle_hours_used: float) -> float:
    """Hours the driver may still work before hitting the rolling 70/8 cap."""
    return max(0.0, cycle_limit_hours() - cycle_hours_used)


def requires_cycle_restart(cycle_hours_used: float, additional_on_duty_hours: float) -> bool:
    """True if adding more on-duty time would blow past the 70-hr/8-day cap,
    meaning a 34-hour restart is required before continuing the trip."""
    return (cycle_hours_used + additional_on_duty_hours) > cycle_limit_hours()


class RuleViolation(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def validate_segment_sequence(segments: list) -> None:
    """Stage-2 defensive validator: re-checks a *generated* schedule against
    every HOS limit. The scheduler is built to never emit an illegal
    schedule, but this acts as the middleware-style safety net requested in
    the spec -- nothing reaches the API response without passing here.

    `segments` is a list of objects exposing `.status`, `.hours` (duration),
    and are assumed to be in chronological order.
    """
    drive_in_window = 0.0
    on_duty_in_window = 0.0
    drive_since_break = 0.0
    cycle_hours = 0.0
    window_open = False

    for seg in segments:
        status = seg.status
        hours = seg.hours

        if status in RESET_STATUSES:
            if hours * 60 >= break_minutes():
                drive_since_break = 0.0
            if hours >= min_off_duty_hours():
                drive_in_window = 0.0
                on_duty_in_window = 0.0
                drive_since_break = 0.0
                window_open = False
            if hours >= restart_hours():
                cycle_hours = 0.0
            continue

        if not window_open:
            window_open = True
            drive_in_window = 0.0
            on_duty_in_window = 0.0

        on_duty_in_window += hours
        cycle_hours += hours

        if status == DRIVING:
            drive_in_window += hours
            drive_since_break += hours

            if drive_in_window > daily_driving_limit_hours() + 1e-6:
                raise RuleViolation(
                    "11_hour_limit_exceeded",
                    f"Driving time in a single duty window ({drive_in_window:.2f}h) exceeds the 11-hour limit.",
                )
            if drive_since_break > break_trigger_hours() + 1e-6:
                raise RuleViolation(
                    "30_min_break_missing",
                    "More than 8 cumulative driving hours elapsed without a 30-minute break.",
                )
        else:
            # a qualifying break resets the "since last break" counter only
            # if it is at least the required break length
            if hours * 60 >= break_minutes():
                drive_since_break = 0.0

        if on_duty_in_window > daily_window_hours() + 1e-6:
            raise RuleViolation(
                "14_hour_window_exceeded",
                f"On-duty time in a single window ({on_duty_in_window:.2f}h) exceeds the 14-hour driving window.",
            )

        if cycle_hours > cycle_limit_hours() + 1e-6:
            raise RuleViolation(
                "70_hour_cycle_exceeded",
                f"Cumulative on-duty hours ({cycle_hours:.2f}h) exceed the 70-hour/8-day limit without a 34-hour restart.",
            )

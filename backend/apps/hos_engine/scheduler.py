"""
The trip scheduler: turns a computed route (legs + distances) into a fully
HOS-compliant, chronologically ordered list of duty-status segments, and
then slices those segments into calendar-day Driver's Daily Logs.

This module NEVER emits an illegal schedule -- every constraint from
hos_engine.rules is enforced inline as segments are built (driving is cut
short and a break/reset is inserted the instant a limit would otherwise be
exceeded). `rules.validate_segment_sequence` is then run as a second,
independent pass over the output as a safety net before it's returned to
the API layer.

Assumptions (per project spec):
  - Property-carrying driver, 70-hr/8-day cycle, no adverse driving
    conditions exception applied.
  - 1 hour on-duty (not driving) for pickup, 1 hour for drop-off.
  - Fuel stop (30 min, on-duty not driving) at least once every 1,000 miles.
  - Rest periods use the Off Duty status (sleeper berth split-rest
    provision is not modeled; a plain 10-hr / 34-hr off-duty period is
    always sufficient to satisfy the same limits and keeps the log
    unambiguous).
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from django.conf import settings

from . import rules

EPS = 1e-6


@dataclass
class Segment:
    status: str
    start: datetime
    end: datetime
    label: str = ""
    cycle_used_after: float = 0.0

    @property
    def hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0


@dataclass
class SchedulerState:
    cycle_used: float
    window_elapsed: float = 0.0   # wall-clock hours since 14-hr window opened
    window_drive: float = 0.0     # driving hours used within the current window
    drive_since_break: float = 0.0
    clock: datetime = field(default_factory=datetime.now)


class Scheduler:
    def __init__(self, start_time: datetime, current_cycle_used_hrs: float):
        self.state = SchedulerState(cycle_used=current_cycle_used_hrs, clock=start_time)
        self.segments: list[Segment] = []

    # ---- segment emission -------------------------------------------------
    def _emit(self, status: str, hours: float, label: str):
        if hours <= EPS:
            return
        start = self.state.clock
        end = start + timedelta(hours=hours)
        self.segments.append(Segment(status=status, start=start, end=end, label=label))
        self.state.clock = end
        self.segments[-1].cycle_used_after = self.state.cycle_used

    def _reset_10hr(self, label="10-hr off-duty reset"):
        self._emit(rules.OFF_DUTY, rules.min_off_duty_hours(), label)
        self.state.window_elapsed = 0.0
        self.state.window_drive = 0.0
        self.state.drive_since_break = 0.0

    def _restart_34hr(self, label="34-hour restart"):
        self._emit(rules.OFF_DUTY, rules.restart_hours(), label)
        self.state.window_elapsed = 0.0
        self.state.window_drive = 0.0
        self.state.drive_since_break = 0.0
        self.state.cycle_used = 0.0

    def _break_30min(self, label="30-minute break"):
        self._emit(rules.OFF_DUTY, rules.break_minutes() / 60.0, label)
        self.state.window_elapsed += rules.break_minutes() / 60.0
        self.state.drive_since_break = 0.0

    # ---- primitive activities ---------------------------------------------
    def drive(self, hours_needed: float, label: str):
        s = self.state
        while hours_needed > EPS:
            if s.cycle_used >= rules.cycle_limit_hours() - EPS:
                self._restart_34hr()
                continue
            if s.window_elapsed >= rules.daily_window_hours() - EPS or s.window_drive >= rules.daily_driving_limit_hours() - EPS:
                self._reset_10hr()
                continue
            if s.drive_since_break >= rules.break_trigger_hours() - EPS:
                self._break_30min()
                continue

            cap = min(
                rules.daily_driving_limit_hours() - s.window_drive,
                rules.daily_window_hours() - s.window_elapsed,
                rules.break_trigger_hours() - s.drive_since_break,
                rules.cycle_limit_hours() - s.cycle_used,
                hours_needed,
            )
            if cap <= EPS:
                # Shouldn't happen given the guards above; fail safe rather than loop forever.
                self._reset_10hr()
                continue

            s.window_elapsed += cap
            s.window_drive += cap
            s.drive_since_break += cap
            s.cycle_used += cap
            self._emit(rules.DRIVING, cap, label)
            hours_needed -= cap

    def on_duty(self, hours_needed: float, label: str):
        s = self.state
        while hours_needed > EPS:
            if s.cycle_used >= rules.cycle_limit_hours() - EPS:
                self._restart_34hr()
                continue
            if s.window_elapsed >= rules.daily_window_hours() - EPS:
                self._reset_10hr()
                continue

            cap = min(
                rules.daily_window_hours() - s.window_elapsed,
                rules.cycle_limit_hours() - s.cycle_used,
                hours_needed,
            )
            if cap <= EPS:
                self._reset_10hr()
                continue

            s.window_elapsed += cap
            s.cycle_used += cap
            self._emit(rules.ON_DUTY_NOT_DRIVING, cap, label)
            hours_needed -= cap
            # Any non-driving interruption of >= 30 min satisfies the
            # driving break requirement too (§395.3(a)(3)(ii) allows the
            # break on duty, off duty, or in the sleeper berth).
            if cap * 60 >= rules.break_minutes():
                s.drive_since_break = 0.0


def build_activity_plan(leg1_miles, leg2_miles, avg_mph, pickup_location, dropoff_location):
    """
    Builds the ordered list of primitive activities for the trip, inserting
    a fuel stop at least once every HOS_FUEL_INTERVAL_MILES of cumulative
    driving distance.

    Returns a list of tuples: (kind, hours, label) where kind is
    "drive" or "on_duty".
    """
    fuel_interval = rules.fuel_interval_miles()
    fuel_minutes = rules.fuel_stop_minutes()
    activities = []

    cumulative_miles = 0.0
    next_fuel_at = fuel_interval

    def drive_leg(miles, leg_label):
        nonlocal cumulative_miles, next_fuel_at
        remaining = miles
        while remaining > EPS:
            distance_to_fuel = next_fuel_at - cumulative_miles
            chunk = min(remaining, distance_to_fuel) if distance_to_fuel > EPS else remaining
            chunk = max(chunk, 0.0)
            if chunk <= EPS:
                # already past a fuel mark without stopping (rounding) -- force a stop
                activities.append(("on_duty", fuel_minutes / 60.0, "Fuel stop"))
                next_fuel_at += fuel_interval
                continue
            hours = chunk / avg_mph
            activities.append(("drive", hours, leg_label))
            cumulative_miles += chunk
            remaining -= chunk
            if remaining > EPS and cumulative_miles >= next_fuel_at - EPS:
                activities.append(("on_duty", fuel_minutes / 60.0, "Fuel stop"))
                next_fuel_at += fuel_interval

    drive_leg(leg1_miles, f"En route to pickup ({pickup_location})")
    activities.append(("on_duty", rules.pickup_dropoff_hours(), f"Pickup at {pickup_location}"))
    drive_leg(leg2_miles, f"En route to drop-off ({dropoff_location})")
    activities.append(("on_duty", rules.pickup_dropoff_hours(), f"Drop-off at {dropoff_location}"))

    return activities


def schedule_trip(
    *,
    leg1_miles: float,
    leg2_miles: float,
    total_duration_hours: float,
    total_distance_miles: float,
    current_cycle_used_hrs: float,
    pickup_location: str,
    dropoff_location: str,
    start_time: datetime | None = None,
) -> list[Segment]:
    """Top-level entry point used by the trips API view."""
    avg_mph = settings.AVERAGE_DRIVING_SPEED_MPH
    if total_distance_miles and total_duration_hours and total_duration_hours > 0:
        computed = total_distance_miles / total_duration_hours
        if 5 <= computed <= 80:  # sanity bound
            avg_mph = computed

    start_time = start_time or datetime.now().replace(hour=6, minute=0, second=0, microsecond=0)

    scheduler = Scheduler(start_time=start_time, current_cycle_used_hrs=current_cycle_used_hrs)
    activities = build_activity_plan(leg1_miles, leg2_miles, avg_mph, pickup_location, dropoff_location)

    for kind, hours, label in activities:
        if kind == "drive":
            scheduler.drive(hours, label)
        else:
            scheduler.on_duty(hours, label)

    # Safety-net validation (stage 2 of the two-stage pipeline).
    rules.validate_segment_sequence(scheduler.segments)

    return scheduler.segments

from datetime import datetime

from django.test import TestCase

from apps.hos_engine import rules
from apps.hos_engine.scheduler import schedule_trip
from apps.hos_engine.day_split import split_into_days


class SchedulerRuleComplianceTests(TestCase):
    """Every generated schedule must independently pass
    rules.validate_segment_sequence -- these tests exercise a range of trip
    sizes to make sure no combination of limits is ever violated."""

    def _run(self, distance_miles, cycle_used=0.0):
        start = datetime(2026, 1, 5, 6, 0, 0)
        segments = schedule_trip(
            leg1_miles=20,
            leg2_miles=distance_miles,
            total_duration_hours=(20 + distance_miles) / 55,
            total_distance_miles=20 + distance_miles,
            current_cycle_used_hrs=cycle_used,
            pickup_location="Pickup Test",
            dropoff_location="Dropoff Test",
            start_time=start,
        )
        rules.validate_segment_sequence(segments)  # raises on any violation
        return segments

    def test_short_trip_single_day(self):
        segments = self._run(distance_miles=200)
        total_drive = sum(s.hours for s in segments if s.status == rules.DRIVING)
        self.assertLessEqual(total_drive, 11 + 1e-6)

    def test_long_trip_requires_multiple_resets(self):
        segments = self._run(distance_miles=2000)
        offs = [s for s in segments if s.status == rules.OFF_DUTY and s.hours >= 10]
        self.assertGreater(len(offs), 0, "Expected at least one qualifying 10-hr+ reset")

    def test_trip_near_cycle_limit_forces_34hr_restart(self):
        segments = self._run(distance_miles=600, cycle_used=65)
        restarts = [s for s in segments if s.status == rules.OFF_DUTY and s.hours >= 34]
        self.assertGreater(len(restarts), 0, "Expected a 34-hour restart when the 70-hr cycle is nearly exhausted")

    def test_no_segment_exceeds_11_hours_driving_in_a_row(self):
        segments = self._run(distance_miles=900)
        for s in segments:
            if s.status == rules.DRIVING:
                self.assertLessEqual(s.hours, 11 + 1e-6)

    def test_day_split_sums_to_24_hours_per_day(self):
        segments = self._run(distance_miles=1200)
        days = split_into_days(segments)
        # First day is partial (trip starts at 06:00, not midnight) and the
        # last day is partial (trip ends mid-shift); only full middle days
        # must sum to exactly 24h.
        for day in days[1:-1]:
            total = sum(day["totals"].values())
            self.assertAlmostEqual(total, 24.0, places=2)

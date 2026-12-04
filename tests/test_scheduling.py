import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from agent.scheduling import within_schedule_grace


class ScheduleWindowTests(unittest.TestCase):
    def setUp(self):
        self.tz = ZoneInfo("America/New_York")

    def test_ikigai_slot_at_nine(self):
        now = datetime(2026, 12, 4, 9, 0, tzinfo=self.tz)
        self.assertTrue(within_schedule_grace(now, 9, 0))

    def test_mahabharata_slot_at_nine_thirty(self):
        now = datetime(2026, 12, 4, 9, 30, tzinfo=self.tz)
        self.assertTrue(within_schedule_grace(now, 9, 30))

    def test_delayed_run_is_allowed(self):
        now = datetime(2026, 12, 4, 10, 45, tzinfo=self.tz)
        self.assertTrue(within_schedule_grace(now, 9, 30))

    def test_early_run_is_rejected(self):
        now = datetime(2026, 12, 4, 8, 59, tzinfo=self.tz)
        self.assertFalse(within_schedule_grace(now, 9, 0))

    def test_run_after_grace_is_rejected(self):
        now = datetime(2026, 12, 4, 11, 31, tzinfo=self.tz)
        self.assertFalse(within_schedule_grace(now, 9, 30))


if __name__ == "__main__":
    unittest.main()

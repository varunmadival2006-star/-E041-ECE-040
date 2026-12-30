import unittest
from datetime import date

from hearing import rules


class EdgeCaseTest(unittest.TestCase):
    def test_exactly_three_logged_days(self):
        self.assertEqual(rules.days_remaining(150, 215, [60, 85, 70]), 17)

    def test_two_logged_days_use_ten_hours(self):
        self.assertEqual(rules.days_remaining(220, 1950, [60, 60]), 2)

    def test_exactly_seventy_percent_passes(self):
        self.assertFalse(rules.underperforms(1050, 150))
        self.assertTrue(rules.underperforms(1049, 150))

    def test_reminder_date_on_run_day(self):
        due = rules.latest_cycle(date(2025, 11, 14), 12, date(2026, 10, 31))
        self.assertEqual(due, date(2026, 11, 14))

    def test_overdue_at_thirty_days(self):
        self.assertEqual(rules.status(date(2026, 10, 1), date(2026, 10, 31)), "OVERDUE")

    def test_24_month_day_is_within_warranty(self):
        day = date(2026, 10, 31)
        self.assertEqual(rules.charge(date(2024, 10, 31), day, 600), 0)


if __name__ == "__main__":
    unittest.main()

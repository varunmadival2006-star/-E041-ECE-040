"""Business rules as pure functions."""
import calendar
from datetime import date, timedelta

LEAD = timedelta(days=14)
OVERDUE_DAYS = 30
SERVICES = (("CLEANING", 6, 600), ("RECEIVER_TUBE", 12, 2500))


def add_months(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def days_remaining(rated_hours, used_tenths, recent):
    """recent = tenths of the last 14 logged days. None if usage is zero."""
    total, count = (sum(recent), len(recent)) if len(recent) >= 3 else (100, 1)
    if total == 0:
        return None
    return (rated_hours * 10 - used_tenths) * count // total


def underperforms(achieved_tenths, rated_hours):
    return achieved_tenths < rated_hours * 7  # below 70%; exactly 70% passes


def latest_cycle(purchase, months, run):
    """Newest due date whose reminder date has arrived, or None."""
    due, n = None, 1
    while add_months(purchase, months * n) - LEAD <= run:
        due, n = add_months(purchase, months * n), n + 1
    return due


def status(due, run):
    if run < due:
        return "DUE_SOON"
    return "OVERDUE" if (run - due).days >= OVERDUE_DAYS else "DUE_TODAY"


def charge(purchase, due, amount):
    """Free up to and including the 24-month warranty day."""
    return 0 if due <= add_months(purchase, 24) else amount

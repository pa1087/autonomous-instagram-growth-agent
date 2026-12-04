"""Helpers for timezone-aware scheduled publishing."""
from datetime import datetime, timedelta


def within_schedule_grace(now: datetime, hour: int, minute: int = 0, grace_minutes: int = 120) -> bool:
    """Return True from the scheduled local time through its late-run grace window."""
    scheduled_at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return scheduled_at <= now <= scheduled_at + timedelta(minutes=grace_minutes)

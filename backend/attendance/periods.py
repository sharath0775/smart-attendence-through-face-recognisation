"""
Period schedule definitions for period-wise attendance tracking.
Provides get_current_period() and determine_period_status() used by
the API /api/attendance/periods endpoint and attendance service.
"""
from datetime import datetime, time
from typing import Dict, Optional

from timezone_utils import wall_clock_to_ist

# Class timetable
PERIOD_SCHEDULE = [
    {"name": "Period 1", "start_str": "09:00", "end_str": "10:00", "start": time(9, 0),  "end": time(10, 0)},
    {"name": "Period 2", "start_str": "10:00", "end_str": "11:00", "start": time(10, 0), "end": time(11, 0)},
    {"name": "Period 3", "start_str": "11:15", "end_str": "12:15", "start": time(11, 15),"end": time(12, 15)},
    {"name": "Period 4", "start_str": "12:15", "end_str": "13:15", "start": time(12, 15),"end": time(13, 15)},
    {"name": "Period 5", "start_str": "14:15", "end_str": "15:10", "start": time(14, 15),"end": time(15, 10)},
    {"name": "Period 6", "start_str": "15:10", "end_str": "16:05", "start": time(15, 10),"end": time(16, 5)},
]

ON_TIME_WINDOW_MINUTES = 15
LATE_WINDOW_MINUTES = 20


def get_current_period(now_dt: Optional[datetime] = None) -> Dict:
    """Return the active period dict for the given time in Asia/Kolkata (defaults to now)."""
    now_dt = wall_clock_to_ist(now_dt)
    t = now_dt.time()

    # Exact match: within a period window
    for p in PERIOD_SCHEDULE:
        if p["start"] <= t < p["end"]:
            return p

    # Before school starts — return Period 1
    if t < PERIOD_SCHEDULE[0]["start"]:
        return PERIOD_SCHEDULE[0]

    # Between periods — return next upcoming period
    for p in PERIOD_SCHEDULE:
        if t < p["start"]:
            return p

    # After school ends — return last period
    return PERIOD_SCHEDULE[-1]


def determine_period_status(scan_dt: Optional[datetime] = None, period: Optional[Dict] = None) -> str:
    """
    Returns 'present', 'late', or 'absent' based on how many minutes
    after period start the student checked in.
      0 – 15 min  → present
      15 – 20 min → late
      > 20 min    → absent
    """
    scan_dt = wall_clock_to_ist(scan_dt)
    period = period or get_current_period(scan_dt)
    period_start_dt = datetime.combine(scan_dt.date(), period["start"], tzinfo=scan_dt.tzinfo)
    elapsed_minutes = (scan_dt - period_start_dt).total_seconds() / 60.0

    if elapsed_minutes <= ON_TIME_WINDOW_MINUTES:
        return "present"
    elif elapsed_minutes <= LATE_WINDOW_MINUTES:
        return "late"
    else:
        return "absent"

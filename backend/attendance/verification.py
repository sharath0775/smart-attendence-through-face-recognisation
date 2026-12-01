"""
Verification rules applied before an attendance mark is accepted:
  - minimum recognition confidence
  - basic liveness heuristic (blink/movement across a short frame burst)
  - cooldown to prevent duplicate marks in a short window
"""
import logging
from datetime import datetime, timedelta
from typing import List

import cv2
import numpy as np
from sqlalchemy.orm import Session

from config import settings
from database import queries
from timezone_utils import now_ist, to_ist, wall_clock_to_ist

logger = logging.getLogger(__name__)


class VerificationResult:
    def __init__(self, passed: bool, reason: str = ""):
        self.passed = passed
        self.reason = reason

    def __bool__(self):
        return self.passed


def check_confidence(confidence: float) -> VerificationResult:
    if confidence < settings.MIN_CONFIDENCE:
        return VerificationResult(False, f"Confidence {confidence:.2f} below threshold "
                                          f"{settings.MIN_CONFIDENCE:.2f}")
    return VerificationResult(True)


def check_cooldown(db: Session, student_id: int) -> VerificationResult:
    """Prevent re-marking attendance for the same student within a cooldown window."""
    record = queries.get_today_attendance(db, student_id)
    if record and record.check_in_time:
        elapsed = now_ist() - to_ist(record.check_in_time)
        if elapsed < timedelta(minutes=settings.ATTENDANCE_COOLDOWN_MINUTES) and record.check_out_time:
            return VerificationResult(False, "Attendance already fully recorded for today")
    return VerificationResult(True)


def check_liveness(frames: List[np.ndarray]) -> VerificationResult:
    """
    Very lightweight liveness heuristic: compares consecutive frames for the same
    face region and requires some pixel-level variation (a static printed photo
    held up to the camera tends to show near-zero variation, while a live face
    naturally shows micro-movement / blinking).

    This is NOT a substitute for a production-grade liveness/anti-spoofing model
    (e.g. a dedicated depth sensor or a trained CNN) -- treat it as a basic guard.
    """
    if len(frames) < 2:
        return VerificationResult(True, "Insufficient frames to assess liveness; skipped")

    diffs = []
    gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
    for a, b in zip(gray_frames, gray_frames[1:]):
        diff = cv2.absdiff(a, b)
        diffs.append(float(np.mean(diff)))

    avg_diff = sum(diffs) / len(diffs)
    # Empirically-tuned low threshold: real faces show at least subtle variation.
    if avg_diff < 0.5:
        return VerificationResult(False, "No movement detected between frames (possible spoof/photo)")
    return VerificationResult(True)


def determine_status(now: datetime = None) -> str:
    """Return 'present' or 'late' based on configured cutoff time in Asia/Kolkata."""
    now = wall_clock_to_ist(now)
    cutoff_h, cutoff_m = map(int, settings.LATE_CUTOFF_TIME.split(":"))
    cutoff = now.replace(hour=cutoff_h, minute=cutoff_m, second=0, microsecond=0)
    return "late" if now > cutoff else "present"


def run_all_checks(db: Session, student_id: int, confidence: float,
                    frames: List[np.ndarray] = None) -> VerificationResult:
    for check in (
        check_confidence(confidence),
        check_cooldown(db, student_id),
        check_liveness(frames or []),
    ):
        if not check:
            return check
    return VerificationResult(True)

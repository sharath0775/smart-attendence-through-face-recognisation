"""
AttendanceService: the orchestrator that a camera loop (or an API endpoint
receiving a snapshot) calls into. It ties together recognition, verification
rules, DB persistence, and parent notifications.
"""
import logging
from typing import List, Optional

import numpy as np
from sqlalchemy.orm import Session

from attendance import verification
from database import queries
from recognition.recognizer import recognizer, RecognitionResult
from notifications.notification_manager import NotificationManager
from timezone_utils import to_ist

logger = logging.getLogger(__name__)


class AttendanceService:
    def __init__(self):
        self.notifier = NotificationManager()

    def process_frame(self, db: Session, frame: np.ndarray,
                       burst_frames: Optional[List[np.ndarray]] = None) -> dict:
        """
        Full pipeline for a single observed frame:
          1. Recognize the face
          2. Run verification checks (confidence, cooldown, basic liveness)
          3. Persist an attendance record
          4. Notify the parent(s)
        Returns a dict describing the outcome, suitable for an API response.
        """
        result: RecognitionResult = recognizer.recognize_frame(db, frame)

        if not result.matched or result.student_id is None:
            return {
                "success": False,
                "reason": "Face not recognized" if result.distance is not None else "No face detected",
                "confidence": result.confidence,
            }

        student = queries.get_student(db, result.student_id)
        if not student:
            return {"success": False, "reason": "Matched student no longer exists"}

        check = verification.run_all_checks(db, student.id, result.confidence, burst_frames)
        if not check.passed:
            return {
                "success": False,
                "reason": check.reason,
                "student_id": student.id,
                "student_name": student.full_name,
                "confidence": result.confidence,
            }

        status = verification.determine_status()
        record = queries.mark_check_in(db, student.id, result.confidence, status=status, verified=True)

        notify_result = self.notifier.notify_attendance(db, student, record)

        return {
            "success": True,
            "student_id": student.id,
            "student_name": student.full_name,
            "student_code": student.student_code,
            "status": record.status,
            "confidence": result.confidence,
            "check_in_time": to_ist(record.check_in_time).isoformat() if record.check_in_time else None,
            "notifications": notify_result,
        }


attendance_service = AttendanceService()

"""
NotificationManager: given an attendance event, formats a message and
dispatches it to each parent via their preferred channel(s), logging the
outcome for auditability.
"""
import logging

from sqlalchemy.orm import Session

from database import queries
from database.models import Student, Attendance
from notifications.telegram import TelegramNotifier
from notifications.whatsapp import WhatsAppNotifier
from timezone_utils import to_ist

logger = logging.getLogger(__name__)


class NotificationManager:
    def __init__(self):
        self.telegram = TelegramNotifier()
        self.whatsapp = WhatsAppNotifier()

    @staticmethod
    def _format_message(student: Student, record: Attendance) -> str:
        check_in_ist = to_ist(record.check_in_time)
        time_str = check_in_ist.strftime("%I:%M %p IST") if check_in_ist else "unknown time"
        status_label = "arrived on time" if record.status == "present" else record.status.upper()
        return (
            f"📚 *Attendance Update*\n"
            f"{student.full_name} ({student.student_code}) checked in at {time_str} "
            f"and is marked *{status_label}*."
        )

    def notify_attendance(self, db: Session, student: Student, record: Attendance) -> list:
        parents = queries.get_parents_for_student(db, student.id)
        if not parents:
            logger.info("No parents on file for student %s; skipping notification", student.student_code)
            return []

        message = self._format_message(student, record)
        results = []

        for parent in parents:
            channels = (
                ["telegram", "whatsapp"] if parent.preferred_channel == "both"
                else [parent.preferred_channel]
            )
            for channel in channels:
                if channel == "telegram":
                    outcome = self.telegram.send_message(parent.telegram_chat_id, message)
                elif channel == "whatsapp":
                    outcome = self.whatsapp.send_message(parent.phone_number, message)
                else:
                    outcome = {"success": False, "error": f"Unknown channel '{channel}'"}

                queries.log_notification(
                    db, channel=channel, message=message, success=outcome.get("success", False),
                    attendance_id=record.id, parent_id=parent.id, error=outcome.get("error"),
                )
                results.append({"parent": parent.name, "channel": channel, **outcome})

        if any(r.get("success") for r in results):
            queries.mark_notified(db, record.id)

        return results

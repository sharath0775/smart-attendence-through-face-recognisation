"""
Reusable CRUD query helpers, kept separate from route handlers and models
so both the API layer and internal services (recognition/attendance) can share them.
"""
from datetime import date as date_cls, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from database.models import Student, Parent, Attendance, NotificationLog
from timezone_utils import now_ist, today_ist, to_ist


# ---------------- Students ----------------

def create_student(db: Session, student_code: str, full_name: str,
                    grade: str = None, section: str = None) -> Student:
    student = Student(student_code=student_code, full_name=full_name, grade=grade, section=section)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


def get_student(db: Session, student_id: int) -> Optional[Student]:
    return db.query(Student).filter(Student.id == student_id).first()


def get_student_by_code(db: Session, student_code: str) -> Optional[Student]:
    return db.query(Student).filter(Student.student_code == student_code).first()


def list_students(db: Session, active_only: bool = True):
    q = db.query(Student)
    if active_only:
        q = q.filter(Student.is_active == True)  # noqa: E712
    return q.order_by(Student.full_name).all()


def update_student_embedding(db: Session, student_id: int, embedding_path: str, photo_path: str = None):
    student = get_student(db, student_id)
    if not student:
        return None
    student.embedding_path = embedding_path
    if photo_path:
        student.photo_path = photo_path
    db.commit()
    db.refresh(student)
    return student


def delete_student(db: Session, student_id: int) -> bool:
    student = get_student(db, student_id)
    if not student:
        return False
    db.delete(student)
    db.commit()
    return True


def list_all_embeddings(db: Session):
    """Return [(student_id, embedding_path), ...] for every student with an enrolled face."""
    rows = db.query(Student.id, Student.embedding_path).filter(Student.embedding_path.isnot(None)).all()
    return rows


# ---------------- Parents ----------------

def add_parent(db: Session, student_id: int, name: str, relation: str = "guardian",
               phone_number: str = None, telegram_chat_id: str = None,
               preferred_channel: str = "telegram") -> Parent:
    parent = Parent(
        student_id=student_id, name=name, relation=relation,
        phone_number=phone_number, telegram_chat_id=telegram_chat_id,
        preferred_channel=preferred_channel,
    )
    db.add(parent)
    db.commit()
    db.refresh(parent)
    return parent


def get_parents_for_student(db: Session, student_id: int):
    return db.query(Parent).filter(Parent.student_id == student_id).all()


def delete_parent(db: Session, parent_id: int) -> bool:
    parent = db.query(Parent).filter(Parent.id == parent_id).first()
    if not parent:
        return False
    db.delete(parent)
    db.commit()
    return True


# ---------------- Attendance ----------------

def get_today_attendance(db: Session, student_id: int, day: date_cls = None) -> Optional[Attendance]:
    day = day or today_ist()
    return db.query(Attendance).filter(
        Attendance.student_id == student_id, Attendance.date == day
    ).first()


def mark_check_in(db: Session, student_id: int, confidence: float,
                   status: str = "present", verified: bool = True) -> Attendance:
    today = today_ist()
    record = get_today_attendance(db, student_id, today)
    now = now_ist()
    if record:
        # Already checked in today; treat as check-out update if not yet set.
        check_in_ist = to_ist(record.check_in_time)
        if not record.check_out_time and check_in_ist and \
                (now - check_in_ist) > timedelta(minutes=1):
            record.check_out_time = now
            db.commit()
            db.refresh(record)
        return record

    record = Attendance(
        student_id=student_id, date=today, check_in_time=now,
        status=status, confidence=confidence, verified=verified,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_attendance_by_date(db: Session, day: date_cls):
    return db.query(Attendance).filter(Attendance.date == day).all()


def list_attendance_for_student(db: Session, student_id: int, start: date_cls = None, end: date_cls = None):
    q = db.query(Attendance).filter(Attendance.student_id == student_id)
    if start:
        q = q.filter(Attendance.date >= start)
    if end:
        q = q.filter(Attendance.date <= end)
    return q.order_by(Attendance.date.desc()).all()


def mark_notified(db: Session, attendance_id: int):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if record:
        record.notified = True
        db.commit()


# ---------------- Notification Logs ----------------

def log_notification(db: Session, channel: str, message: str, success: bool,
                      attendance_id: int = None, parent_id: int = None, error: str = None):
    log = NotificationLog(
        attendance_id=attendance_id, parent_id=parent_id, channel=channel,
        message=message, success=success, error=error,
    )
    db.add(log)
    db.commit()
    return log

"""
Tests for consistent Asia/Kolkata (IST) timezone handling across
legacy naive-UTC records, new IST records, API serialization, and notifications.
"""
import sys
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from database.database import Base, get_db  # noqa: E402
from database import models, queries  # noqa: E402
from main import app  # noqa: E402
from notifications.notification_manager import NotificationManager  # noqa: E402
from timezone_utils import APP_TZ, to_ist, today_ist  # noqa: E402


def _make_memory_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal


def test_to_ist_avoids_double_conversion():
    naive_utc = datetime(2026, 11, 30, 16, 10, 39)
    converted = to_ist(naive_utc)
    assert converted.hour == 21
    assert converted.minute == 40
    assert converted.utcoffset().total_seconds() == 19800

    # Passing an already-IST aware datetime must NOT shift by +5:30 again.
    already_ist = datetime(2026, 11, 30, 21, 40, 39, tzinfo=APP_TZ)
    same = to_ist(already_ist)
    assert same.hour == 21
    assert same.minute == 40
    assert same.utcoffset().total_seconds() == 19800


def test_sqlite_legacy_utc_and_new_ist_records():
    SessionLocal = _make_memory_session()
    db = SessionLocal()

    s1 = queries.create_student(db, student_code="S_OLD", full_name="Legacy Student")
    s2 = queries.create_student(db, student_code="S_NEW", full_name="New Student")

    # Legacy naive UTC record written before fix (16:10:39 UTC == 21:40:39 IST)
    db.execute(
        text(
            "INSERT INTO attendance (student_id, date, check_in_time, status, confidence, verified, notified, created_at) "
            "VALUES (:sid, '2026-11-30', '2026-11-30 16:10:39.061723', 'late', 0.9, 1, 1, '2026-11-30 16:10:39.063929')"
        ),
        {"sid": s1.id},
    )
    db.commit()

    legacy_rec = db.query(models.Attendance).filter(models.Attendance.student_id == s1.id).first()
    assert legacy_rec.check_in_time.hour == 21
    assert legacy_rec.check_in_time.minute == 40
    assert legacy_rec.check_in_time.isoformat().endswith("+05:30")

    msg = NotificationManager._format_message(s1, legacy_rec)
    assert "09:40 PM IST" in msg

    # New record uses IST directly and does not double-shift
    new_rec = queries.mark_check_in(db, s2.id, confidence=0.95)
    assert new_rec.check_in_time.tzinfo is not None
    assert new_rec.check_in_time.utcoffset().total_seconds() == 19800
    assert abs((datetime.now(APP_TZ) - new_rec.check_in_time).total_seconds()) < 10

    db.expire_all()
    reloaded = db.query(models.Attendance).filter(models.Attendance.student_id == s2.id).first()
    assert reloaded.check_in_time.hour == new_rec.check_in_time.hour
    assert reloaded.check_in_time.minute == new_rec.check_in_time.minute
    db.close()


def test_api_serializes_legacy_utc_and_ist_without_double_conversion():
    SessionLocal = _make_memory_session()
    db = SessionLocal()

    s1 = queries.create_student(db, student_code="S_LEG", full_name="Legacy API")
    s2 = queries.create_student(db, student_code="S_IST", full_name="IST API")
    today_str = today_ist().isoformat()

    db.execute(
        text(
            "INSERT INTO attendance (student_id, date, check_in_time, status, confidence, verified, notified, created_at) "
            "VALUES (:sid, :day, '2026-11-30 16:10:39.061723', 'late', 0.85, 1, 1, '2026-11-30 16:10:39.063929')"
        ),
        {"sid": s1.id, "day": today_str},
    )
    db.execute(
        text(
            "INSERT INTO attendance (student_id, date, check_in_time, status, confidence, verified, notified, created_at) "
            "VALUES (:sid, :day, '2026-11-30 21:52:40.992112+05:30', 'late', 0.90, 1, 0, '2026-11-30 21:52:40.994140+05:30')"
        ),
        {"sid": s2.id, "day": today_str},
    )
    db.commit()

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        resp = client.get("/api/attendance/today")
        assert resp.status_code == 200
        by_student = {r["student_id"]: r["check_in_time"] for r in resp.json()}
        assert by_student[s1.id] == "2026-11-30T21:40:39.061723+05:30"
        assert by_student[s2.id] == "2026-11-30T21:52:40.992112+05:30"
    finally:
        app.dependency_overrides.clear()
        db.close()

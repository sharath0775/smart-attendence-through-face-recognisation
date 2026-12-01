"""
Unit tests for the notification manager and channel senders.
External HTTP calls (Telegram/Twilio) are mocked out entirely.
"""
import sys
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from database.database import Base  # noqa: E402
from database import queries  # noqa: E402
from notifications.notification_manager import NotificationManager  # noqa: E402
from notifications.telegram import TelegramNotifier  # noqa: E402


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture()
def student_with_parent(db_session):
    student = queries.create_student(db_session, student_code="S100", full_name="Grace Hopper")
    parent = queries.add_parent(
        db_session, student_id=student.id, name="Margaret Hopper",
        telegram_chat_id="12345", preferred_channel="telegram",
    )
    return student, parent


def test_format_message_includes_name_and_status(db_session, student_with_parent):
    student, _ = student_with_parent
    record = queries.mark_check_in(db_session, student.id, confidence=0.9, status="present")
    message = NotificationManager._format_message(student, record)
    assert student.full_name in message
    assert "on time" in message.lower()


def test_notify_attendance_sends_via_telegram(monkeypatch, db_session, student_with_parent):
    student, parent = student_with_parent
    record = queries.mark_check_in(db_session, student.id, confidence=0.9)

    sent = {}

    def fake_send(self, chat_id, message):
        sent["chat_id"] = chat_id
        sent["message"] = message
        return {"success": True}

    monkeypatch.setattr(TelegramNotifier, "send_message", fake_send)

    manager = NotificationManager()
    results = manager.notify_attendance(db_session, student, record)

    assert sent["chat_id"] == "12345"
    assert len(results) == 1
    assert results[0]["success"] is True
    assert results[0]["channel"] == "telegram"


def test_notify_attendance_no_parents_returns_empty(db_session):
    student = queries.create_student(db_session, student_code="S200", full_name="Alan Turing")
    record = queries.mark_check_in(db_session, student.id, confidence=0.9)

    manager = NotificationManager()
    results = manager.notify_attendance(db_session, student, record)
    assert results == []


def test_notify_attendance_logs_failed_send(monkeypatch, db_session, student_with_parent):
    student, parent = student_with_parent
    record = queries.mark_check_in(db_session, student.id, confidence=0.9)

    monkeypatch.setattr(
        TelegramNotifier, "send_message",
        lambda self, chat_id, message: {"success": False, "error": "boom"},
    )

    manager = NotificationManager()
    results = manager.notify_attendance(db_session, student, record)

    assert results[0]["success"] is False
    assert results[0]["error"] == "boom"
    # record should NOT be marked notified since nothing succeeded
    db_session.refresh(record)
    assert record.notified is False


def test_telegram_notifier_not_configured_without_token():
    notifier = TelegramNotifier(bot_token="")
    result = notifier.send_message("12345", "hello")
    assert result["success"] is False
    assert "not configured" in result["error"]

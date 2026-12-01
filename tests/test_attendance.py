"""
Unit tests for attendance verification rules and the attendance DB queries,
run against an in-memory SQLite database.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from database.database import Base  # noqa: E402
from database import models, queries  # noqa: E402
from attendance import verification  # noqa: E402


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture()
def student(db_session):
    return queries.create_student(db_session, student_code="S001", full_name="Ada Lovelace", grade="10", section="A")


# ---------------- verification.check_confidence ----------------

def test_check_confidence_passes_above_threshold():
    result = verification.check_confidence(0.9)
    assert result.passed is True


def test_check_confidence_fails_below_threshold():
    result = verification.check_confidence(0.1)
    assert result.passed is False
    assert "below threshold" in result.reason


# ---------------- verification.check_liveness ----------------

def test_check_liveness_skips_with_too_few_frames():
    result = verification.check_liveness([np.zeros((10, 10, 3), dtype=np.uint8)])
    assert result.passed is True


def test_check_liveness_fails_for_identical_frames():
    frame = np.full((20, 20, 3), 128, dtype=np.uint8)
    result = verification.check_liveness([frame.copy(), frame.copy(), frame.copy()])
    assert result.passed is False


def test_check_liveness_passes_for_varying_frames():
    rng = np.random.default_rng(0)
    frames = [rng.integers(0, 255, (20, 20, 3), dtype=np.uint8) for _ in range(3)]
    result = verification.check_liveness(frames)
    assert result.passed is True


# ---------------- verification.determine_status ----------------

def test_determine_status_present_before_cutoff():
    early = datetime.now().replace(hour=7, minute=0)
    assert verification.determine_status(early) == "present"


def test_determine_status_late_after_cutoff():
    late = datetime.now().replace(hour=9, minute=0)
    assert verification.determine_status(late) == "late"


# ---------------- queries.mark_check_in / cooldown ----------------

def test_mark_check_in_creates_new_record(db_session, student):
    record = queries.mark_check_in(db_session, student.id, confidence=0.9)
    assert record.student_id == student.id
    assert record.check_in_time is not None
    assert record.status == "present"


def test_mark_check_in_is_idempotent_same_day(db_session, student):
    first = queries.mark_check_in(db_session, student.id, confidence=0.9)
    second = queries.mark_check_in(db_session, student.id, confidence=0.9)
    assert first.id == second.id  # no duplicate row for the same day


def test_check_cooldown_blocks_when_already_checked_out(db_session, student):
    record = queries.mark_check_in(db_session, student.id, confidence=0.9)
    record.check_out_time = datetime.utcnow()
    db_session.commit()

    result = verification.check_cooldown(db_session, student.id)
    assert result.passed is False


def test_check_cooldown_allows_first_time_checkin(db_session, student):
    result = verification.check_cooldown(db_session, student.id)
    assert result.passed is True

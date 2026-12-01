"""
SQLAlchemy ORM models for the Smart Attendance System.
"""
from sqlalchemy import (
    Column, Integer, String, Float, ForeignKey, Boolean, Date, UniqueConstraint
)
from sqlalchemy.orm import relationship

from database.database import Base
from timezone_utils import ISTDateTime, now_ist, today_ist


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_code = Column(String(50), unique=True, index=True, nullable=False)  # roll no / admission no
    full_name = Column(String(150), nullable=False)
    grade = Column(String(20), nullable=True)
    section = Column(String(20), nullable=True)
    embedding_path = Column(String(255), nullable=True)  # path to .npy embeddings file
    photo_path = Column(String(255), nullable=True)  # reference photo
    is_active = Column(Boolean, default=True)
    created_at = Column(ISTDateTime, default=now_ist)

    parents = relationship("Parent", back_populates="student", cascade="all, delete-orphan")
    attendance_records = relationship("Attendance", back_populates="student", cascade="all, delete-orphan")


class Parent(Base):
    __tablename__ = "parents"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    name = Column(String(150), nullable=False)
    relation = Column(String(50), default="guardian")  # mother, father, guardian
    phone_number = Column(String(30), nullable=True)  # E.164 format, used for WhatsApp
    telegram_chat_id = Column(String(50), nullable=True)
    preferred_channel = Column(String(20), default="telegram")  # telegram | whatsapp | both
    created_at = Column(ISTDateTime, default=now_ist)

    student = relationship("Student", back_populates="parents")


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("student_id", "date", name="uq_student_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    date = Column(Date, nullable=False, default=today_ist)
    check_in_time = Column(ISTDateTime, nullable=True)
    check_out_time = Column(ISTDateTime, nullable=True)
    status = Column(String(20), default="present")  # present | late | absent
    confidence = Column(Float, nullable=True)  # recognition confidence score
    verified = Column(Boolean, default=False)
    notified = Column(Boolean, default=False)
    created_at = Column(ISTDateTime, default=now_ist)

    student = relationship("Student", back_populates="attendance_records")


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    attendance_id = Column(Integer, ForeignKey("attendance.id"), nullable=True)
    parent_id = Column(Integer, ForeignKey("parents.id"), nullable=True)
    channel = Column(String(20), nullable=False)  # telegram | whatsapp
    message = Column(String(500), nullable=False)
    success = Column(Boolean, default=False)
    error = Column(String(255), nullable=True)
    sent_at = Column(ISTDateTime, default=now_ist)

"""
/api/attendance routes: mark attendance from a live frame/upload, and
query historical attendance records.
"""
import logging
from datetime import date, datetime
from typing import List, Optional

import cv2
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from database.database import get_db
from database import queries
from attendance.attendance import attendance_service
from attendance import periods
from camera.camera import Camera
from timezone_utils import today_ist, to_ist

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/attendance", tags=["attendance"])


@router.get("/periods")
def get_period_schedule():
    """Return the full period timetable and which period is currently active."""
    curr = periods.get_current_period()
    return {
        "current_period": curr,
        "schedule": [
            {"name": p["name"], "start": p["start_str"], "end": p["end_str"]}
            for p in periods.PERIOD_SCHEDULE
        ],
    }


class AttendanceOut(BaseModel):
    id: int
    student_id: int
    date: date
    check_in_time: Optional[datetime]
    check_out_time: Optional[datetime]
    status: str
    confidence: Optional[float]
    verified: bool
    notified: bool

    @field_validator("check_in_time", "check_out_time", mode="before")
    @classmethod
    def _normalize_ist(cls, value):
        return to_ist(value)

    class Config:
        from_attributes = True


@router.post("/mark/camera")
def mark_from_camera(db: Session = Depends(get_db)):
    """
    Capture a short burst from the server-attached camera, run the full
    recognize -> verify -> record -> notify pipeline, and return the outcome.
    Intended to be called on a loop (e.g. every few seconds) by a kiosk client.
    """
    try:
        with Camera() as cam:
            burst = cam.capture_burst(3, delay_seconds=0.2)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    result = attendance_service.process_frame(db, frame=burst[-1], burst_frames=burst)
    return result


@router.post("/mark/upload")
async def mark_from_upload(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Mark attendance from a single uploaded snapshot (e.g. a kiosk tablet camera)."""
    content = await file.read()
    arr = np.frombuffer(content, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Could not decode uploaded image")

    result = attendance_service.process_frame(db, frame=frame)
    return result


@router.get("/today", response_model=List[AttendanceOut])
def get_today(db: Session = Depends(get_db)):
    return queries.list_attendance_by_date(db, today_ist())


@router.get("/by-date/{day}", response_model=List[AttendanceOut])
def get_by_date(day: date, db: Session = Depends(get_db)):
    return queries.list_attendance_by_date(db, day)


@router.get("/student/{student_id}", response_model=List[AttendanceOut])
def get_for_student(student_id: int, start: Optional[date] = None, end: Optional[date] = None,
                     db: Session = Depends(get_db)):
    if not queries.get_student(db, student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    return queries.list_attendance_for_student(db, student_id, start=start, end=end)

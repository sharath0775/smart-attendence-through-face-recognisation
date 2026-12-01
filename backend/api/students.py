"""
/api/students routes: CRUD for student records plus face enrollment endpoints.
"""
import io
import logging
from typing import List, Optional

import cv2
import numpy as np
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database.database import get_db
from database import queries
from recognition.enrollment import EnrollmentService, EnrollmentError
from recognition.recognizer import recognizer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/students", tags=["students"])
enrollment_service = EnrollmentService()


class StudentCreate(BaseModel):
    student_code: str
    full_name: str
    grade: Optional[str] = None
    section: Optional[str] = None


class StudentOut(BaseModel):
    id: int
    student_code: str
    full_name: str
    grade: Optional[str]
    section: Optional[str]
    is_active: bool
    has_face_enrolled: bool

    class Config:
        from_attributes = True


def _to_out(student) -> StudentOut:
    return StudentOut(
        id=student.id, student_code=student.student_code, full_name=student.full_name,
        grade=student.grade, section=student.section, is_active=student.is_active,
        has_face_enrolled=bool(student.embedding_path),
    )


@router.get("", response_model=List[StudentOut])
def list_students(active_only: bool = True, db: Session = Depends(get_db)):
    students = queries.list_students(db, active_only=active_only)
    return [_to_out(s) for s in students]


@router.get("/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = queries.get_student(db, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return _to_out(student)


@router.post("", response_model=StudentOut, status_code=201)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    if queries.get_student_by_code(db, payload.student_code):
        raise HTTPException(status_code=409, detail="A student with this code already exists")
    student = queries.create_student(
        db, student_code=payload.student_code, full_name=payload.full_name,
        grade=payload.grade, section=payload.section,
    )
    return _to_out(student)


@router.delete("/{student_id}", status_code=204)
def delete_student(student_id: int, db: Session = Depends(get_db)):
    if not queries.delete_student(db, student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    recognizer.load_known_faces(db, force=True)


@router.post("/{student_id}/enroll/camera")
def enroll_via_camera(student_id: int, samples: int = 5, db: Session = Depends(get_db)):
    """Trigger an in-person enrollment using the server-attached camera."""
    try:
        result = enrollment_service.enroll_from_camera(db, student_id, samples=samples)
    except EnrollmentError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    recognizer.load_known_faces(db, force=True)
    return result


@router.post("/{student_id}/enroll/upload")
async def enroll_via_upload(student_id: int, files: List[UploadFile] = File(...),
                             db: Session = Depends(get_db)):
    """Enroll a student from one or more uploaded photos (e.g. from a phone or admin PC)."""
    images = []
    for f in files:
        content = await f.read()
        arr = np.frombuffer(content, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is not None:
            images.append(frame)

    if not images:
        raise HTTPException(status_code=400, detail="No valid image files were uploaded")

    try:
        result = enrollment_service.enroll_from_images(db, student_id, images)
    except EnrollmentError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    recognizer.load_known_faces(db, force=True)
    return result

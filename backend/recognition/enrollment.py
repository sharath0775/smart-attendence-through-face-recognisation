"""
Enrollment: capture a student's face (from camera or an uploaded image),
compute a robust embedding, and persist it against their student record.
"""
import logging
from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np
from sqlalchemy.orm import Session

from config import settings
from camera.camera import Camera
from camera.face_detector import FaceDetector
from recognition.embeddings import compute_embedding, average_embeddings, save_embedding
from database import queries

logger = logging.getLogger(__name__)


class EnrollmentError(Exception):
    pass


class EnrollmentService:
    def __init__(self):
        self.detector = FaceDetector()

    def enroll_from_camera(self, db: Session, student_id: int, samples: int = None) -> dict:
        """Capture several frames from the live camera and enroll the student."""
        samples = samples or settings.ENROLLMENT_SAMPLES
        student = queries.get_student(db, student_id)
        if not student:
            raise EnrollmentError(f"No student with id {student_id}")

        embeddings: List[np.ndarray] = []
        best_frame = None
        with Camera() as cam:
            frames = cam.capture_burst(samples)

        for frame in frames:
            box = self.detector.detect_largest(frame)
            if box is None:
                continue
            emb = compute_embedding(frame, box=box, is_bgr=True)
            if emb is not None:
                embeddings.append(emb)
                best_frame = frame if best_frame is None else best_frame

        return self._finalize_enrollment(db, student, embeddings, best_frame)

    def enroll_from_images(self, db: Session, student_id: int, images: List[np.ndarray]) -> dict:
        """Enroll a student from a list of already-decoded BGR images (e.g. uploaded via API)."""
        student = queries.get_student(db, student_id)
        if not student:
            raise EnrollmentError(f"No student with id {student_id}")

        embeddings: List[np.ndarray] = []
        best_frame = None
        for frame in images:
            box = self.detector.detect_largest(frame)
            if box is None:
                continue
            emb = compute_embedding(frame, box=box, is_bgr=True)
            if emb is not None:
                embeddings.append(emb)
                best_frame = frame if best_frame is None else best_frame

        return self._finalize_enrollment(db, student, embeddings, best_frame)

    def _finalize_enrollment(self, db: Session, student, embeddings: List[np.ndarray],
                              best_frame: Optional[np.ndarray]) -> dict:
        if not embeddings:
            raise EnrollmentError(
                "No face could be detected in any of the captured/uploaded images. "
                "Ensure good lighting and that the face is clearly visible."
            )

        final_embedding = average_embeddings(embeddings)
        embedding_path = save_embedding(student.student_code, final_embedding)

        photo_path = None
        if best_frame is not None:
            photo_path = str(Path(settings.STUDENT_FACES_DIR) / f"{student.student_code}.jpg")
            cv2.imwrite(photo_path, best_frame)

        queries.update_student_embedding(db, student.id, embedding_path, photo_path)
        logger.info("Enrolled student %s (%s) using %d sample(s)",
                    student.student_code, student.full_name, len(embeddings))

        return {
            "student_id": student.id,
            "student_code": student.student_code,
            "samples_used": len(embeddings),
            "embedding_path": embedding_path,
            "photo_path": photo_path,
        }

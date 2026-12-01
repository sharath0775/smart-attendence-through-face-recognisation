"""
Recognizer: loads all enrolled student embeddings and matches a newly
observed face against them, returning the closest match (if any) with
a confidence score.
"""
import logging
from dataclasses import dataclass
from typing import List, Optional

import numpy as np
from sqlalchemy.orm import Session

from config import settings
from recognition.embeddings import load_embedding, euclidean_distance, distance_to_confidence
from database import queries

logger = logging.getLogger(__name__)


@dataclass
class RecognitionResult:
    student_id: Optional[int]
    distance: Optional[float]
    confidence: float
    matched: bool


class Recognizer:
    def __init__(self):
        self._cache_student_ids: List[int] = []
        self._cache_embeddings: List[np.ndarray] = []
        self._loaded = False

    def load_known_faces(self, db: Session, force: bool = False):
        """Load (or refresh) all enrolled embeddings from disk into memory for fast comparisons."""
        if self._loaded and not force:
            return
        rows = queries.list_all_embeddings(db)
        self._cache_student_ids = []
        self._cache_embeddings = []
        for student_id, embedding_path in rows:
            try:
                self._cache_embeddings.append(load_embedding(embedding_path))
                self._cache_student_ids.append(student_id)
            except FileNotFoundError:
                logger.warning("Embedding file missing for student %s: %s", student_id, embedding_path)
        self._loaded = True
        logger.info("Loaded %d known face embeddings", len(self._cache_student_ids))

    def recognize(self, db: Session, embedding: np.ndarray,
                  tolerance: float = None) -> RecognitionResult:
        """
        Compare an observed embedding against all known students.
        Returns the closest match if its distance is within `tolerance`.
        """
        tolerance = tolerance if tolerance is not None else settings.RECOGNITION_TOLERANCE
        self.load_known_faces(db)

        if not self._cache_embeddings:
            return RecognitionResult(student_id=None, distance=None, confidence=0.0, matched=False)

        distances = [euclidean_distance(embedding, known) for known in self._cache_embeddings]
        best_idx = int(np.argmin(distances))
        best_distance = distances[best_idx]
        confidence = distance_to_confidence(best_distance, tolerance)

        matched = best_distance <= tolerance and confidence >= settings.MIN_CONFIDENCE
        return RecognitionResult(
            student_id=self._cache_student_ids[best_idx] if matched else None,
            distance=best_distance,
            confidence=confidence,
            matched=matched,
        )

    def recognize_frame(self, db: Session, frame_bgr: np.ndarray) -> RecognitionResult:
        """Convenience: detect the largest face in a frame, embed it, and recognize it."""
        from camera.face_detector import FaceDetector
        from recognition.embeddings import compute_embedding

        detector = FaceDetector()
        box = detector.detect_largest(frame_bgr)
        if box is None:
            return RecognitionResult(student_id=None, distance=None, confidence=0.0, matched=False)

        embedding = compute_embedding(frame_bgr, box=box, is_bgr=True)
        if embedding is None:
            return RecognitionResult(student_id=None, distance=None, confidence=0.0, matched=False)

        return self.recognize(db, embedding)


# Module-level singleton so the in-memory embedding cache is shared across API requests.
recognizer = Recognizer()

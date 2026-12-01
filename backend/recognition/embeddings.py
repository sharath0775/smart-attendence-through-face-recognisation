"""
Face embedding generation (128-d vectors via face_recognition/dlib) and
on-disk storage as .npy files, one per student, under data/embeddings/.
"""
import logging
import ntpath
from pathlib import Path
from typing import List, Optional

import numpy as np

from config import settings

logger = logging.getLogger(__name__)


def compute_embedding(frame_rgb_or_bgr: np.ndarray, box=None, is_bgr: bool = True) -> Optional[np.ndarray]:
    """
    Compute a single 128-d face embedding from an image.
    If `box` (top, right, bottom, left) is given, encoding is restricted to that face;
    otherwise the first detected face in the image is used.
    """
    import cv2
    import face_recognition  # lazy import: dlib is a heavy optional dependency
    rgb = cv2.cvtColor(frame_rgb_or_bgr, cv2.COLOR_BGR2RGB) if is_bgr else frame_rgb_or_bgr

    known_locations = [box] if box else None
    encodings = face_recognition.face_encodings(rgb, known_face_locations=known_locations)
    if not encodings:
        return None
    return encodings[0]


def average_embeddings(embeddings: List[np.ndarray]) -> np.ndarray:
    """Average multiple embeddings captured during enrollment into one robust vector."""
    stacked = np.stack(embeddings, axis=0)
    return np.mean(stacked, axis=0)


def save_embedding(student_code: str, embedding: np.ndarray) -> str:
    """Persist an embedding to disk, returning the path (as a string) for DB storage."""
    path = Path(settings.EMBEDDINGS_DIR) / f"{student_code}.npy"
    np.save(path, embedding)
    logger.info("Saved embedding for %s -> %s", student_code, path)
    return str(path)


def load_embedding(path: str) -> np.ndarray:
    candidate = Path(path)
    if not candidate.exists():
        fallback = Path(settings.EMBEDDINGS_DIR) / ntpath.basename(str(path))
        if fallback.exists():
            logger.debug("Resolved embedding path fallback: %s -> %s", path, fallback)
            candidate = fallback
    return np.load(candidate)


def euclidean_distance(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(a - b))


def distance_to_confidence(distance: float, tolerance: float = None) -> float:
    """
    Convert a face-distance value into a rough 0-1 'confidence' score for display/UX purposes.
    Not a calibrated probability -- just a monotonic, human-friendly transform.
    """
    tolerance = tolerance or settings.RECOGNITION_TOLERANCE
    confidence = max(0.0, 1.0 - (distance / (tolerance * 2)))
    return round(min(confidence, 1.0), 4)

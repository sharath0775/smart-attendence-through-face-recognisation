"""
Face detection: locates face bounding boxes in a frame.
Uses the `face_recognition` library (dlib-backed) which gives both
detection and, later, 128-d embeddings via recognition/embeddings.py.
"""
import logging
from typing import List, Tuple

import cv2
import numpy as np

from config import settings

logger = logging.getLogger(__name__)

BoundingBox = Tuple[int, int, int, int]  # (top, right, bottom, left) -- face_recognition convention


class FaceDetector:
    def __init__(self, model: str = None, upsample: int = 1):
        # 'hog' is fast/CPU-friendly, 'cnn' is more accurate but needs a GPU for real-time use.
        self.model = model or settings.FACE_DETECTION_MODEL
        self.upsample = upsample

    @staticmethod
    def _to_rgb(frame_bgr: np.ndarray) -> np.ndarray:
        return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

    def detect(self, frame_bgr: np.ndarray) -> List[BoundingBox]:
        """Return a list of face bounding boxes found in the frame."""
        import face_recognition  # lazy import: dlib is a heavy optional dependency
        rgb = self._to_rgb(frame_bgr)
        boxes = face_recognition.face_locations(
            rgb, number_of_times_to_upsample=self.upsample, model=self.model
        )
        return boxes

    def detect_largest(self, frame_bgr: np.ndarray) -> BoundingBox:
        """Convenience: return only the largest detected face (closest to camera)."""
        boxes = self.detect(frame_bgr)
        if not boxes:
            return None
        def area(box):
            top, right, bottom, left = box
            return (bottom - top) * (right - left)
        return max(boxes, key=area)

    @staticmethod
    def crop(frame_bgr: np.ndarray, box: BoundingBox, margin: float = 0.2) -> np.ndarray:
        """Crop the face region out of the frame with a small margin, clipped to bounds."""
        top, right, bottom, left = box
        h, w = frame_bgr.shape[:2]
        box_h, box_w = bottom - top, right - left
        top = max(0, int(top - box_h * margin))
        bottom = min(h, int(bottom + box_h * margin))
        left = max(0, int(left - box_w * margin))
        right = min(w, int(right + box_w * margin))
        return frame_bgr[top:bottom, left:right]

    @staticmethod
    def draw_boxes(frame_bgr: np.ndarray, boxes: List[BoundingBox], labels: List[str] = None) -> np.ndarray:
        """Return a copy of the frame with bounding boxes (and optional labels) drawn — for debugging/UI."""
        out = frame_bgr.copy()
        labels = labels or [""] * len(boxes)
        for (top, right, bottom, left), label in zip(boxes, labels):
            cv2.rectangle(out, (left, top), (right, bottom), (0, 200, 0), 2)
            if label:
                cv2.putText(out, label, (left, max(0, top - 10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 0), 2)
        return out

"""
Thin wrapper around OpenCV's VideoCapture with context-manager support,
so the rest of the codebase never touches cv2.VideoCapture directly.
"""
import logging
import time
from typing import Optional

import cv2
import numpy as np

from config import settings

logger = logging.getLogger(__name__)


class Camera:
    def __init__(self, index: int = None, width: int = None, height: int = None):
        self.index = index if index is not None else settings.CAMERA_INDEX
        self.width = width or settings.FRAME_WIDTH
        self.height = height or settings.FRAME_HEIGHT
        self._cap: Optional[cv2.VideoCapture] = None

    def open(self):
        self._cap = cv2.VideoCapture(self.index)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        if not self._cap.isOpened():
            raise RuntimeError(f"Could not open camera at index {self.index}")
        logger.info("Camera %s opened (%sx%s)", self.index, self.width, self.height)
        return self

    def read_frame(self) -> np.ndarray:
        """Grab a single BGR frame. Raises if the camera isn't open or read fails."""
        if self._cap is None:
            raise RuntimeError("Camera is not open. Call open() first or use as a context manager.")
        ok, frame = self._cap.read()
        if not ok:
            raise RuntimeError("Failed to read frame from camera")
        return frame

    def capture_burst(self, n: int, delay_seconds: float = 0.15):
        """Capture n frames in quick succession (used for enrollment)."""
        frames = []
        for _ in range(n):
            frames.append(self.read_frame())
            time.sleep(delay_seconds)
        return frames

    def release(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None
            logger.info("Camera %s released", self.index)

    def __enter__(self):
        return self.open()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()

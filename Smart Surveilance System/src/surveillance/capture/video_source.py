"""Video capture from webcam, files, or RTSP streams."""

from __future__ import annotations

import sys
import time

import cv2

from surveillance.config import CameraConfig


def _is_local_camera(source: str | int) -> bool:
    return isinstance(source, int) or (isinstance(source, str) and source.isdigit())


def _camera_index(source: str | int) -> int:
    return int(source)


def _create_capture(source: str | int) -> cv2.VideoCapture:
    """Open a capture device with Windows-friendly backend fallbacks."""
    if _is_local_camera(source):
        index = _camera_index(source)
        backends: list[int | None] = []

        if sys.platform == "win32":
            # DirectShow only — MSMF often fails with error -1072875772 on Windows.
            backends.extend([cv2.CAP_DSHOW, None])
        else:
            backends.append(None)

        seen: set[int | None] = set()
        for backend in backends:
            if backend in seen:
                continue
            seen.add(backend)

            cap = (
                cv2.VideoCapture(index)
                if backend is None
                else cv2.VideoCapture(index, backend)
            )
            if cap.isOpened():
                ok, _ = cap.read()
                if ok:
                    return cap
                cap.release()
                continue
            cap.release()

        raise RuntimeError(
            f"Failed to open webcam index {index}. "
            "Check Windows camera privacy settings and close other apps using the camera."
        )

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video source: {source}")
    return cap


class VideoSource:
    def __init__(self, camera: CameraConfig) -> None:
        self.camera = camera
        self._cap: cv2.VideoCapture | None = None

    def open(self) -> None:
        self._cap = _create_capture(self.camera.source)

        if self.camera.width > 0 and self.camera.height > 0:
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.camera.width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.camera.height)
        if self.camera.fps > 0:
            self._cap.set(cv2.CAP_PROP_FPS, self.camera.fps)

        # Warm up local cameras — first frames are often empty on Windows.
        if _is_local_camera(self.camera.source):
            for _ in range(10):
                self._cap.read()
                time.sleep(0.05)

    def read(self):
        if self._cap is None:
            raise RuntimeError("Video source is not open. Call open() first.")

        for _ in range(5):
            ok, frame = self._cap.read()
            if ok and frame is not None:
                return ok, frame
            time.sleep(0.05)

        return False, None

    @property
    def fps(self) -> float:
        if self._cap is None:
            return float(self.camera.fps)
        return self._cap.get(cv2.CAP_PROP_FPS) or float(self.camera.fps)

    @property
    def frame_size(self) -> tuple[int, int]:
        if self._cap is None:
            return self.camera.width, self.camera.height
        width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        return width, height

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()

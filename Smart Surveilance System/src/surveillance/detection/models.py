"""Data models for detections and tracking."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Detection:
    track_id: int | None
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2

    @property
    def center(self) -> tuple[int, int]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    @property
    def foot_point(self) -> tuple[int, int]:
        """Bottom-center of bounding box — better for zone intrusion tests."""
        x1, _, x2, y2 = self.bbox
        return ((x1 + x2) // 2, y2)

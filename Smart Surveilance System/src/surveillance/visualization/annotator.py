"""Frame annotation for zones, detections, and alerts."""

from __future__ import annotations

import cv2
import numpy as np

from surveillance.config import ZoneConfig
from surveillance.detection.models import Detection


class Annotator:
    ZONE_COLORS = [
        (0, 255, 255),
        (255, 128, 0),
        (128, 0, 255),
        (0, 200, 100),
    ]

    def __init__(self, line_width: int = 2) -> None:
        self.line_width = line_width

    def draw_zones(
        self,
        frame,
        zones: dict[str, ZoneConfig],
        active_zone_ids: set[str] | None = None,
    ):
        active_zone_ids = active_zone_ids or set()
        overlay = frame.copy()

        for index, (zone_id, zone) in enumerate(zones.items()):
            color = self.ZONE_COLORS[index % len(self.ZONE_COLORS)]
            polygon = np.array(zone.points, dtype=np.int32)
            is_active = zone_id in active_zone_ids
            fill_alpha = 0.35 if is_active else 0.15

            cv2.fillPoly(overlay, [polygon], color)
            cv2.polylines(
                frame,
                [polygon],
                isClosed=True,
                color=color,
                thickness=self.line_width + (1 if is_active else 0),
            )

            centroid = polygon.mean(axis=0).astype(int)
            label = zone.label
            if is_active:
                label = f"! {label}"
            cv2.putText(
                frame,
                label,
                tuple(centroid),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
                cv2.LINE_AA,
            )

        cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
        return frame

    def draw_detections(
        self,
        frame,
        detections: list[Detection],
        zone_membership: dict[int, set[str]] | None = None,
    ):
        zone_membership = zone_membership or {}

        for detection in detections:
            x1, y1, x2, y2 = detection.bbox
            in_zone = bool(zone_membership.get(detection.track_id or -1))
            color = (0, 0, 255) if in_zone else (0, 255, 0)

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, self.line_width)
            label = f"{detection.class_name} {detection.confidence:.2f}"
            if detection.track_id is not None:
                label = f"#{detection.track_id} {label}"

            (tw, th), _ = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(
                frame,
                label,
                (x1 + 2, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

            foot = detection.foot_point
            cv2.circle(frame, foot, 4, color, -1)

        return frame

    def draw_status_bar(self, frame, camera_name: str, alert_count: int, fps: float):
        text = f"{camera_name} | Alerts: {alert_count} | FPS: {fps:.1f}"
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 30), (20, 20, 20), -1)
        cv2.putText(
            frame,
            text,
            (10, 22),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
        return frame

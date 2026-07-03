"""YOLO11 object detection and tracking wrapper."""

from __future__ import annotations

from ultralytics import YOLO

from surveillance.config import AppConfig, resolve_model_path
from surveillance.detection.models import Detection


class Detector:
    def __init__(self, config: AppConfig) -> None:
        model_path = resolve_model_path(config)
        self.model = YOLO(str(model_path))
        self.config = config

    def track(self, frame) -> list[Detection]:
        results = self.model.track(
            frame,
            persist=self.config.settings.tracking.persist,
            tracker=self.config.settings.tracking.tracker,
            conf=self.config.settings.model.conf,
            iou=self.config.settings.model.iou,
            classes=self.config.settings.target_classes,
            device=self.config.settings.model.device or None,
            verbose=False,
        )

        detections: list[Detection] = []
        if not results or results[0].boxes is None:
            return detections

        result = results[0]
        names = result.names or {}

        for box in result.boxes:
            track_id = int(box.id.item()) if box.id is not None else None
            class_id = int(box.cls.item())
            confidence = float(box.conf.item())
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())

            detections.append(
                Detection(
                    track_id=track_id,
                    class_id=class_id,
                    class_name=names.get(class_id, str(class_id)),
                    confidence=confidence,
                    bbox=(x1, y1, x2, y2),
                )
            )

        return detections

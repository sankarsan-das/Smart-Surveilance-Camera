"""Main surveillance pipeline orchestrating capture, detection, zones, and alerts."""

from __future__ import annotations

import time
from pathlib import Path

import cv2

from surveillance.alerts.alert_engine import AlertEngine
from surveillance.capture.video_source import VideoSource
from surveillance.config import AppConfig
from surveillance.detection.detector import Detector
from surveillance.visualization.annotator import Annotator
from surveillance.zones.zone_manager import ZoneManager


class SurveillancePipeline:
    def __init__(self, config: AppConfig, camera_id: str | None = None) -> None:
        self.config = config
        self.camera_id = camera_id or config.default_camera

        if self.camera_id not in config.cameras:
            raise ValueError(f"Unknown camera: {self.camera_id}")

        self.camera = config.cameras[self.camera_id]
        camera_zones = config.zones.get(self.camera_id, {})

        self.video_source = VideoSource(self.camera)
        self.detector = Detector(config)
        self.zone_manager = ZoneManager(
            camera_id=self.camera_id,
            zones=camera_zones,
            loitering_seconds=config.alerts.loitering_seconds,
        )
        self.alert_engine = AlertEngine(config)
        self.annotator = Annotator(line_width=config.settings.visualization.line_width)

        self._writer: cv2.VideoWriter | None = None
        self._total_alerts = 0

    def _setup_writer(self, frame_size: tuple[int, int]) -> None:
        viz = self.config.settings.visualization
        if not viz.save_output:
            return

        output_path = Path(self.config.project_root / viz.output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self._writer = cv2.VideoWriter(
            str(output_path),
            fourcc,
            self.video_source.fps,
            frame_size,
        )

    def run(self) -> None:
        print(f"Starting Smart Surveillance — {self.camera.name} ({self.camera_id})")
        print("Press 'q' to quit")

        with self.video_source:
            frame_size = self.video_source.frame_size
            self._setup_writer(frame_size)

            if self.config.settings.visualization.show_window:
                cv2.namedWindow("Smart Surveillance", cv2.WINDOW_NORMAL)

            prev_time = time.time()
            frame_count = 0

            while True:
                ok, frame = self.video_source.read()
                if not ok:
                    print(
                        "End of stream or failed to read frame.\n"
                        "Tips: close other apps using the webcam, check Windows "
                        "Settings > Privacy > Camera, or try source: 1 in "
                        "config/cameras.yaml."
                    )
                    break

                detections = self.detector.track(frame)
                zone_events, zone_membership = self.zone_manager.evaluate(detections)
                triggered = self.alert_engine.process(frame, zone_events)
                self._total_alerts += len(triggered)

                active_zones = {
                    zone_id
                    for zones in zone_membership.values()
                    for zone_id in zones
                }

                annotated = frame.copy()
                camera_zones = self.config.zones.get(self.camera_id, {})
                self.annotator.draw_zones(annotated, camera_zones, active_zones)
                self.annotator.draw_detections(annotated, detections, zone_membership)

                now = time.time()
                fps = 1.0 / max(now - prev_time, 1e-6)
                prev_time = now
                frame_count += 1

                self.annotator.draw_status_bar(
                    annotated,
                    self.camera.name,
                    self._total_alerts,
                    fps,
                )

                if self._writer:
                    self._writer.write(annotated)

                if self.config.settings.visualization.show_window:
                    cv2.imshow("Smart Surveillance", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break

        if self._writer:
            self._writer.release()
        cv2.destroyAllWindows()
        print(f"Session ended. Total alerts: {self._total_alerts}")

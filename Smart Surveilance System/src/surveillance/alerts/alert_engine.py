"""Alert rules engine with threshold, cooldown, and notification dispatch."""

from __future__ import annotations

import time
from collections import deque
from pathlib import Path

import cv2

from surveillance.alerts.notifiers import (
    AlertLogger,
    ConsoleNotifier,
    EmailNotifier,
    WebhookNotifier,
)
from surveillance.config import AppConfig
from surveillance.zones.zone_events import ZoneEvent


class AlertEngine:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._recent_detections: deque[float] = deque()
        self._last_alert_time: dict[str, float] = {}
        self._console = ConsoleNotifier()
        self._email = EmailNotifier(config)
        self._webhook = WebhookNotifier(config)
        self._logger = (
            AlertLogger(Path(config.project_root / config.alerts.log_path))
            if config.alerts.log_events
            else None
        )
        self.snapshot_dir = Path(config.project_root / config.alerts.snapshot_dir)
        if config.alerts.save_snapshots:
            self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def _detection_threshold_met(self) -> bool:
        threshold = self.config.alerts.detection_threshold
        now = time.time()
        window_start = now - threshold.window_seconds

        while self._recent_detections and self._recent_detections[0] < window_start:
            self._recent_detections.popleft()

        self._recent_detections.append(now)
        return len(self._recent_detections) >= threshold.count

    def _cooldown_key(self, event: ZoneEvent) -> str:
        return f"{event.camera_id}:{event.zone_id}:{event.track_id}:{event.event_type.value}"

    def _in_cooldown(self, event: ZoneEvent) -> bool:
        key = self._cooldown_key(event)
        last = self._last_alert_time.get(key)
        if last is None:
            return False
        return (time.time() - last) < self.config.alerts.cooldown_seconds

    def _save_snapshot(self, frame, event: ZoneEvent) -> Path | None:
        if not self.config.alerts.save_snapshots:
            return None

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = (
            f"{event.camera_id}_{event.zone_id}_{event.event_type.value}_{timestamp}.jpg"
        )
        path = self.snapshot_dir / filename
        cv2.imwrite(str(path), frame)
        return path

    def process(self, frame, events: list[ZoneEvent]) -> list[ZoneEvent]:
        triggered: list[ZoneEvent] = []

        for event in events:
            if self._in_cooldown(event):
                continue

            if event.event_type.value == "intrusion" and not self._detection_threshold_met():
                continue

            snapshot_path = self._save_snapshot(frame, event)
            channels = self.config.alerts.channels

            if channels.get("console", True):
                self._console.send(event, snapshot_path)

            if channels.get("email", False):
                self._email.send(event, snapshot_path)

            if channels.get("webhook", False):
                self._webhook.send(event, snapshot_path)

            if self._logger:
                self._logger.log(event, snapshot_path)

            self._last_alert_time[self._cooldown_key(event)] = time.time()
            triggered.append(event)

        return triggered

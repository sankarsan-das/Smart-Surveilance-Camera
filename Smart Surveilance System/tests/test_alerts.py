"""Tests for alert cooldown and threshold logic."""

import sys
import time
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from surveillance.alerts.alert_engine import AlertEngine
from surveillance.config import AlertConfig, AppConfig, DetectionThreshold, Settings
from surveillance.zones.zone_events import ZoneEvent, ZoneEventType


def _make_config(threshold_count: int = 1) -> AppConfig:
    return AppConfig(
        settings=Settings(),
        cameras={},
        default_camera="camera_01",
        zones={},
        alerts=AlertConfig(
            detection_threshold=DetectionThreshold(count=threshold_count, window_seconds=5.0),
            cooldown_seconds=60.0,
            channels={"console": False, "email": False, "webhook": False},
            save_snapshots=False,
            log_events=False,
        ),
        env=MagicMock(),
        project_root=Path(__file__).resolve().parents[1],
    )


def _make_event(track_id: int = 1) -> ZoneEvent:
    return ZoneEvent(
        event_type=ZoneEventType.INTRUSION,
        camera_id="camera_01",
        zone_id="back_door",
        zone_label="Back Door",
        track_id=track_id,
        class_name="person",
        confidence=0.92,
        message="person detected in Back Door",
    )


def test_alert_triggers_after_threshold():
    config = _make_config(threshold_count=2)
    engine = AlertEngine(config)
    frame = np.zeros((480, 640, 3), dtype=np.uint8)

    first = engine.process(frame, [_make_event()])
    assert len(first) == 0

    second = engine.process(frame, [_make_event()])
    assert len(second) == 1


def test_cooldown_prevents_duplicate():
    config = _make_config(threshold_count=1)
    engine = AlertEngine(config)
    frame = np.zeros((480, 640, 3), dtype=np.uint8)

    first = engine.process(frame, [_make_event()])
    assert len(first) == 1

    second = engine.process(frame, [_make_event()])
    assert len(second) == 0

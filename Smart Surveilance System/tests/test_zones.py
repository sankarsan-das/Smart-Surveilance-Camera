"""Tests for zone geometry logic."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from surveillance.config import ZoneConfig
from surveillance.detection.models import Detection
from surveillance.zones.zone_manager import ZoneManager


def test_point_inside_zone():
    zones = {
        "test_zone": ZoneConfig(
            label="Test",
            points=[[100, 100], [300, 100], [300, 300], [100, 300]],
            alert_classes=[0],
        )
    }
    manager = ZoneManager("camera_01", zones, loitering_seconds=0)

    detection = Detection(
        track_id=1,
        class_id=0,
        class_name="person",
        confidence=0.9,
        bbox=(150, 150, 200, 280),
    )
    events, membership = manager.evaluate([detection])

    assert "test_zone" in membership[1]
    assert len(events) >= 1
    assert events[0].event_type.value == "intrusion"


def test_point_outside_zone():
    zones = {
        "test_zone": ZoneConfig(
            label="Test",
            points=[[100, 100], [300, 100], [300, 300], [100, 300]],
            alert_classes=[0],
        )
    }
    manager = ZoneManager("camera_01", zones, loitering_seconds=0)

    detection = Detection(
        track_id=2,
        class_id=0,
        class_name="person",
        confidence=0.9,
        bbox=(400, 400, 450, 500),
    )
    events, membership = manager.evaluate([detection])

    assert 2 not in membership or "test_zone" not in membership.get(2, set())
    assert len(events) == 0


def test_class_filter():
    zones = {
        "test_zone": ZoneConfig(
            label="Test",
            points=[[0, 0], [500, 0], [500, 500], [0, 500]],
            alert_classes=[0],
        )
    }
    manager = ZoneManager("camera_01", zones, loitering_seconds=0)

    dog = Detection(
        track_id=3,
        class_id=16,
        class_name="dog",
        confidence=0.85,
        bbox=(100, 100, 200, 200),
    )
    events, _ = manager.evaluate([dog])
    assert len(events) == 0

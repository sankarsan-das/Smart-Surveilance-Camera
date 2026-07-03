"""Polygon zone management and intrusion detection."""

from __future__ import annotations

import cv2
import numpy as np

from surveillance.config import ZoneConfig
from surveillance.detection.models import Detection
from surveillance.tracking.track_state import TrackStateManager
from surveillance.zones.zone_events import ZoneEvent, ZoneEventType


class ZoneManager:
    def __init__(
        self,
        camera_id: str,
        zones: dict[str, ZoneConfig],
        loitering_seconds: float = 15.0,
    ) -> None:
        self.camera_id = camera_id
        self.zones = zones
        self.loitering_seconds = loitering_seconds
        self._track_states = TrackStateManager()
        self._previous_zone_membership: dict[int, set[str]] = {}

    def _point_in_zone(self, point: tuple[int, int], zone: ZoneConfig) -> bool:
        polygon = np.array(zone.points, dtype=np.int32)
        result = cv2.pointPolygonTest(polygon, point, False)
        return result >= 0

    def evaluate(
        self, detections: list[Detection]
    ) -> tuple[list[ZoneEvent], dict[int, set[str]]]:
        events: list[ZoneEvent] = []
        current_membership: dict[int, set[str]] = {}

        for detection in detections:
            if detection.track_id is None:
                continue

            track_id = detection.track_id
            self._track_states.update(
                track_id, detection.class_id, detection.class_name
            )

            point = detection.foot_point
            in_zones: set[str] = set()

            for zone_id, zone in self.zones.items():
                if detection.class_id not in zone.alert_classes:
                    continue
                if not self._point_in_zone(point, zone):
                    continue

                in_zones.add(zone_id)
                previous = self._previous_zone_membership.get(track_id, set())

                if zone_id not in previous:
                    self._track_states.mark_zone_entry(track_id, zone_id)
                    events.append(
                        ZoneEvent(
                            event_type=ZoneEventType.INTRUSION,
                            camera_id=self.camera_id,
                            zone_id=zone_id,
                            zone_label=zone.label,
                            track_id=track_id,
                            class_name=detection.class_name,
                            confidence=detection.confidence,
                            message=(
                                f"{detection.class_name} detected in {zone.label}"
                            ),
                        )
                    )

                if self.loitering_seconds > 0:
                    dwell = self._track_states.dwell_seconds(track_id, zone_id)
                    if dwell >= self.loitering_seconds:
                        events.append(
                            ZoneEvent(
                                event_type=ZoneEventType.LOITERING,
                                camera_id=self.camera_id,
                                zone_id=zone_id,
                                zone_label=zone.label,
                                track_id=track_id,
                                class_name=detection.class_name,
                                confidence=detection.confidence,
                                message=(
                                    f"{detection.class_name} loitering in "
                                    f"{zone.label} ({dwell:.0f}s)"
                                ),
                            )
                        )

            current_membership[track_id] = in_zones

            previous_zones = self._previous_zone_membership.get(track_id, set())
            for exited_zone in previous_zones - in_zones:
                self._track_states.mark_zone_exit(track_id, exited_zone)

        self._previous_zone_membership = current_membership
        self._track_states.prune_stale()
        return events, current_membership

    def get_zone_polygons(self) -> dict[str, np.ndarray]:
        return {
            zone_id: np.array(zone.points, dtype=np.int32)
            for zone_id, zone in self.zones.items()
        }

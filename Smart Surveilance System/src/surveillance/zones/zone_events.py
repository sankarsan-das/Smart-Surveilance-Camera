"""Zone event types."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ZoneEventType(str, Enum):
    INTRUSION = "intrusion"
    LOITERING = "loitering"


@dataclass
class ZoneEvent:
    event_type: ZoneEventType
    camera_id: str
    zone_id: str
    zone_label: str
    track_id: int | None
    class_name: str
    confidence: float
    message: str

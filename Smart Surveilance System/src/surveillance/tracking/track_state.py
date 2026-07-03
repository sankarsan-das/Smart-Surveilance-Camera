"""Per-track state for dwell and loitering detection."""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class TrackState:
    track_id: int
    class_id: int
    class_name: str
    first_seen: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)
    zones_entered: set[str] = field(default_factory=set)
    zone_entry_times: dict[str, float] = field(default_factory=dict)


class TrackStateManager:
    def __init__(self) -> None:
        self._tracks: dict[int, TrackState] = {}

    def update(self, track_id: int, class_id: int, class_name: str) -> TrackState:
        now = time.time()
        if track_id not in self._tracks:
            self._tracks[track_id] = TrackState(
                track_id=track_id,
                class_id=class_id,
                class_name=class_name,
            )
        state = self._tracks[track_id]
        state.last_seen = now
        state.class_id = class_id
        state.class_name = class_name
        return state

    def mark_zone_entry(self, track_id: int, zone_id: str) -> None:
        state = self._tracks.get(track_id)
        if state is None:
            return
        if zone_id not in state.zones_entered:
            state.zones_entered.add(zone_id)
            state.zone_entry_times[zone_id] = time.time()

    def mark_zone_exit(self, track_id: int, zone_id: str) -> None:
        state = self._tracks.get(track_id)
        if state is None:
            return
        state.zones_entered.discard(zone_id)
        state.zone_entry_times.pop(zone_id, None)

    def dwell_seconds(self, track_id: int, zone_id: str) -> float:
        state = self._tracks.get(track_id)
        if state is None or zone_id not in state.zone_entry_times:
            return 0.0
        return time.time() - state.zone_entry_times[zone_id]

    def prune_stale(self, max_age_seconds: float = 5.0) -> None:
        now = time.time()
        stale = [
            tid
            for tid, state in self._tracks.items()
            if now - state.last_seen > max_age_seconds
        ]
        for tid in stale:
            del self._tracks[tid]

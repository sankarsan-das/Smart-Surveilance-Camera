"""Interactive zone calibration — click polygon corners on the first camera frame."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from surveillance.config import load_config
from surveillance.capture.video_source import VideoSource


class ZoneCalibrator:
    def __init__(self, camera_id: str) -> None:
        self.config = load_config()
        self.camera_id = camera_id
        self.points: list[list[int]] = []
        self.window = "Zone Calibration — click corners, press 's' to save, 'r' reset, 'q' quit"

    def _mouse_callback(self, event, x, y, _flags, _param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.points.append([x, y])
            print(f"  Point {len(self.points)}: ({x}, {y})")

    def run(self, zone_id: str, zone_label: str) -> None:
        camera = self.config.cameras[self.camera_id]
        with VideoSource(camera) as source:
            ok, frame = source.read()
            if not ok:
                raise RuntimeError("Could not read frame from camera")

        cv2.namedWindow(self.window)
        cv2.setMouseCallback(self.window, self._mouse_callback)

        print(f"Calibrating zone '{zone_id}' for camera '{self.camera_id}'")
        print("Left-click to add polygon points. Need at least 3 points.")

        while True:
            display = frame.copy()
            if len(self.points) >= 1:
                for i, pt in enumerate(self.points):
                    cv2.circle(display, tuple(pt), 5, (0, 255, 255), -1)
                    if i > 0:
                        cv2.line(display, tuple(self.points[i - 1]), tuple(pt), (0, 255, 255), 2)
                if len(self.points) >= 3:
                    cv2.line(display, tuple(self.points[-1]), tuple(self.points[0]), (0, 255, 255), 2)

            cv2.putText(
                display,
                f"Zone: {zone_label} | Points: {len(self.points)}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
            )
            cv2.imshow(self.window, display)
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break
            if key == ord("r"):
                self.points.clear()
                print("Points reset.")
            if key == ord("s") and len(self.points) >= 3:
                self._save_zone(zone_id, zone_label)
                break

        cv2.destroyAllWindows()

    def _save_zone(self, zone_id: str, zone_label: str) -> None:
        zones_path = PROJECT_ROOT / "config" / "zones.json"
        with zones_path.open(encoding="utf-8") as f:
            zones = json.load(f)

        if self.camera_id not in zones:
            zones[self.camera_id] = {}

        zones[self.camera_id][zone_id] = {
            "label": zone_label,
            "points": self.points,
            "alert_classes": [0],
            "description": f"Calibrated zone: {zone_label}",
        }

        with zones_path.open("w", encoding="utf-8") as f:
            json.dump(zones, f, indent=2)

        print(f"Saved zone '{zone_id}' with {len(self.points)} points to {zones_path}")


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Interactive zone calibration tool")
    parser.add_argument("--camera", default=None, help="Camera ID")
    parser.add_argument("--zone-id", default="custom_zone", help="Zone identifier")
    parser.add_argument("--label", default="Custom Zone", help="Display label")
    args = parser.parse_args()

    config = load_config()
    camera_id = args.camera or config.default_camera

    calibrator = ZoneCalibrator(camera_id)
    calibrator.run(args.zone_id, args.label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

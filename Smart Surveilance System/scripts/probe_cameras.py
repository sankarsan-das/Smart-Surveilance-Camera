"""Probe which webcam indices work on this machine."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def probe_index(index: int) -> bool:
    backends = [cv2.CAP_DSHOW, None] if sys.platform == "win32" else [None]
    for backend in backends:
        cap = cv2.VideoCapture(index) if backend is None else cv2.VideoCapture(index, backend)
        if not cap.isOpened():
            cap.release()
            continue
        ok, frame = cap.read()
        backend_name = "default" if backend is None else "DirectShow"
        cap.release()
        if ok and frame is not None:
            h, w = frame.shape[:2]
            print(f"  camera {index}: OK ({w}x{h}, backend={backend_name})")
            return True
    print(f"  camera {index}: not available")
    return False


def main() -> int:
    print("Scanning webcam indices 0-3...")
    working = [i for i in range(4) if probe_index(i)]
    if working:
        print(f"\nUse source: {working[0]} in config/cameras.yaml")
    else:
        print(
            "\nNo working webcam found. Check Windows Settings > Privacy > Camera "
            "and close apps that may be using the camera."
        )
    return 0 if working else 1


if __name__ == "__main__":
    raise SystemExit(main())

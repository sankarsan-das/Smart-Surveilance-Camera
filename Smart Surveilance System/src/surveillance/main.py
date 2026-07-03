"""CLI entry point for the Smart Surveillance System."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running as `python src/surveillance/main.py`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from surveillance.config import load_config
from surveillance.pipeline import SurveillancePipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smart Surveillance System — YOLO11 real-time threat detection"
    )
    parser.add_argument(
        "--camera",
        type=str,
        default=None,
        help="Camera ID from config/cameras.yaml (default: default_camera)",
    )
    parser.add_argument(
        "--no-display",
        action="store_true",
        help="Disable live preview window",
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save annotated output video to data/outputs/",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config()

    if args.no_display:
        config.settings.visualization.show_window = False
    if args.save:
        config.settings.visualization.save_output = True

    try:
        pipeline = SurveillancePipeline(config, camera_id=args.camera)
        pipeline.run()
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

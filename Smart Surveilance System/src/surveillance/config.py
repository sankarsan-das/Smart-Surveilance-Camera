"""Configuration loading for the surveillance system."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"


@dataclass
class ModelConfig:
    path: str = "models/yolo11n.pt"
    conf: float = 0.45
    iou: float = 0.5
    device: str = ""


@dataclass
class TrackingConfig:
    tracker: str = "botsort.yaml"
    persist: bool = True


@dataclass
class VisualizationConfig:
    show_window: bool = True
    save_output: bool = False
    output_path: str = "data/outputs/annotated.mp4"
    line_width: int = 2


@dataclass
class Settings:
    model: ModelConfig = field(default_factory=ModelConfig)
    tracking: TrackingConfig = field(default_factory=TrackingConfig)
    target_classes: list[int] = field(default_factory=lambda: [0])
    visualization: VisualizationConfig = field(default_factory=VisualizationConfig)


@dataclass
class CameraConfig:
    name: str
    source: str | int
    width: int = 1280
    height: int = 720
    fps: int = 30


@dataclass
class ZoneConfig:
    label: str
    points: list[list[int]]
    alert_classes: list[int] = field(default_factory=lambda: [0])
    description: str = ""


@dataclass
class DetectionThreshold:
    count: int = 3
    window_seconds: float = 5.0


@dataclass
class AlertConfig:
    detection_threshold: DetectionThreshold = field(default_factory=DetectionThreshold)
    cooldown_seconds: float = 30.0
    loitering_seconds: float = 15.0
    channels: dict[str, bool] = field(
        default_factory=lambda: {"console": True, "email": False, "webhook": False}
    )
    save_snapshots: bool = True
    snapshot_dir: str = "data/snapshots"
    log_events: bool = True
    log_path: str = "data/logs/alerts.csv"


@dataclass
class EnvConfig:
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    alert_from_email: str = ""
    alert_to_email: str = ""
    webhook_url: str = ""


@dataclass
class AppConfig:
    settings: Settings
    cameras: dict[str, CameraConfig]
    default_camera: str
    zones: dict[str, dict[str, ZoneConfig]]
    alerts: AlertConfig
    env: EnvConfig
    project_root: Path = PROJECT_ROOT


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _resolve_path(relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


def load_config() -> AppConfig:
    load_dotenv(PROJECT_ROOT / ".env")

    settings_raw = _load_yaml(CONFIG_DIR / "settings.yaml")
    cameras_raw = _load_yaml(CONFIG_DIR / "cameras.yaml")
    alerts_raw = _load_yaml(CONFIG_DIR / "alerts.yaml")

    with (CONFIG_DIR / "zones.json").open(encoding="utf-8") as f:
        zones_raw = json.load(f)

    model = ModelConfig(**settings_raw.get("model", {}))
    tracking = TrackingConfig(**settings_raw.get("tracking", {}))
    visualization = VisualizationConfig(**settings_raw.get("visualization", {}))

    settings = Settings(
        model=model,
        tracking=tracking,
        target_classes=settings_raw.get("target_classes", [0]),
        visualization=visualization,
    )

    cameras: dict[str, CameraConfig] = {}
    for cam_id, cam_data in cameras_raw.get("cameras", {}).items():
        source = cam_data["source"]
        if isinstance(source, str) and source.isdigit():
            source = int(source)
        cameras[cam_id] = CameraConfig(
            name=cam_data.get("name", cam_id),
            source=source,
            width=cam_data.get("width", 1280),
            height=cam_data.get("height", 720),
            fps=cam_data.get("fps", 30),
        )

    zones: dict[str, dict[str, ZoneConfig]] = {}
    for camera_id, camera_zones in zones_raw.items():
        zones[camera_id] = {}
        for zone_id, zone_data in camera_zones.items():
            zones[camera_id][zone_id] = ZoneConfig(
                label=zone_data.get("label", zone_id),
                points=zone_data["points"],
                alert_classes=zone_data.get("alert_classes", [0]),
                description=zone_data.get("description", ""),
            )

    threshold_raw = alerts_raw.get("detection_threshold", {})
    alerts = AlertConfig(
        detection_threshold=DetectionThreshold(**threshold_raw),
        cooldown_seconds=alerts_raw.get("cooldown_seconds", 30.0),
        loitering_seconds=alerts_raw.get("loitering_seconds", 15.0),
        channels=alerts_raw.get(
            "channels", {"console": True, "email": False, "webhook": False}
        ),
        save_snapshots=alerts_raw.get("save_snapshots", True),
        snapshot_dir=alerts_raw.get("snapshot_dir", "data/snapshots"),
        log_events=alerts_raw.get("log_events", True),
        log_path=alerts_raw.get("log_path", "data/logs/alerts.csv"),
    )

    env = EnvConfig(
        smtp_host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_user=os.getenv("SMTP_USER", ""),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        alert_from_email=os.getenv("ALERT_FROM_EMAIL", ""),
        alert_to_email=os.getenv("ALERT_TO_EMAIL", ""),
        webhook_url=os.getenv("WEBHOOK_URL", ""),
    )

    return AppConfig(
        settings=settings,
        cameras=cameras,
        default_camera=cameras_raw.get("default_camera", next(iter(cameras), "")),
        zones=zones,
        alerts=alerts,
        env=env,
    )


def resolve_model_path(config: AppConfig) -> Path:
    return _resolve_path(config.settings.model.path)

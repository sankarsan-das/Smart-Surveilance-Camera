"""Notification channels for surveillance alerts."""

from __future__ import annotations

import csv
import json
import smtplib
import ssl
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from urllib import request

from surveillance.config import AppConfig
from surveillance.zones.zone_events import ZoneEvent


class ConsoleNotifier:
    def send(self, event: ZoneEvent, snapshot_path: Path | None = None) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(
            f"[ALERT {timestamp}] [{event.event_type.value.upper()}] "
            f"{event.message} | camera={event.camera_id} "
            f"zone={event.zone_id} track={event.track_id}"
        )
        if snapshot_path:
            print(f"  Snapshot: {snapshot_path}")


class EmailNotifier:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def send(self, event: ZoneEvent, snapshot_path: Path | None = None) -> bool:
        env = self.config.env
        if not env.smtp_user or not env.alert_to_email:
            return False

        msg = MIMEMultipart()
        msg["From"] = env.alert_from_email or env.smtp_user
        msg["To"] = env.alert_to_email
        msg["Subject"] = f"[Smart Surveillance] {event.event_type.value.title()}: {event.zone_label}"

        body = (
            f"Security Alert\n\n"
            f"Type: {event.event_type.value}\n"
            f"Camera: {event.camera_id}\n"
            f"Zone: {event.zone_label} ({event.zone_id})\n"
            f"Object: {event.class_name} (track #{event.track_id})\n"
            f"Confidence: {event.confidence:.2f}\n"
            f"Message: {event.message}\n"
            f"Time: {datetime.now().isoformat()}\n"
        )
        msg.attach(MIMEText(body, "plain"))

        if snapshot_path and snapshot_path.exists():
            with snapshot_path.open("rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{snapshot_path.name}"',
            )
            msg.attach(part)

        context = ssl.create_default_context()
        with smtplib.SMTP(env.smtp_host, env.smtp_port) as server:
            server.starttls(context=context)
            server.login(env.smtp_user, env.smtp_password)
            server.send_message(msg)
        return True


class WebhookNotifier:
    def __init__(self, config: AppConfig) -> None:
        self.url = config.env.webhook_url

    def send(self, event: ZoneEvent, snapshot_path: Path | None = None) -> bool:
        if not self.url:
            return False

        payload = {
            "event_type": event.event_type.value,
            "camera_id": event.camera_id,
            "zone_id": event.zone_id,
            "zone_label": event.zone_label,
            "track_id": event.track_id,
            "class_name": event.class_name,
            "confidence": event.confidence,
            "message": event.message,
            "snapshot": str(snapshot_path) if snapshot_path else None,
            "timestamp": datetime.now().isoformat(),
        }
        data = json.dumps(payload).encode("utf-8")
        req = request.Request(
            self.url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with request.urlopen(req, timeout=10):
            pass
        return True


class AlertLogger:
    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.log_path.exists():
            with self.log_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        "timestamp",
                        "event_type",
                        "camera_id",
                        "zone_id",
                        "zone_label",
                        "track_id",
                        "class_name",
                        "confidence",
                        "message",
                        "snapshot_path",
                    ]
                )

    def log(self, event: ZoneEvent, snapshot_path: Path | None = None) -> None:
        with self.log_path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    datetime.now().isoformat(),
                    event.event_type.value,
                    event.camera_id,
                    event.zone_id,
                    event.zone_label,
                    event.track_id,
                    event.class_name,
                    f"{event.confidence:.4f}",
                    event.message,
                    str(snapshot_path) if snapshot_path else "",
                ]
            )

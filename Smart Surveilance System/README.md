# Smart Surveillance System

Real-time threat detection powered by [Ultralytics YOLO11](https://www.ultralytics.com/blog/smart-surveillance-ultralytics-yolo11). Detects and tracks objects in live video, monitors configurable zones, and sends alerts when threats are detected — while filtering out harmless activity like pets.

## Features

- **Live video capture** — webcam, video files, or RTSP IP cameras
- **YOLO11 detection + tracking** — BoT-SORT multi-object tracking with persistent IDs
- **Zone-based alerts** — polygon regions with person-only filtering (ignore dogs/cats)
- **Smart alert rules** — detection threshold, cooldown, and loitering detection
- **Notifications** — console, email (with snapshot), and webhook channels
- **Zone calibration tool** — interactive polygon drawing on camera frames
- **Event logging** — CSV audit trail and annotated snapshot capture

## Project Structure

```
Smart Surveilance System/
├── config/                  # YAML/JSON configuration
│   ├── settings.yaml        # Model, tracking, visualization
│   ├── cameras.yaml         # Video sources
│   ├── zones.json           # Monitoring polygons per camera
│   └── alerts.yaml          # Thresholds and notification channels
├── data/
│   ├── videos/              # Test footage
│   ├── snapshots/           # Alert captures
│   ├── logs/                # CSV event logs
│   └── outputs/             # Annotated recordings
├── models/                  # YOLO weights (auto-downloaded)
├── scripts/
│   └── calibrate_zones.py   # Interactive zone setup
├── src/surveillance/        # Core application code
│   ├── capture/             # Video input
│   ├── detection/           # YOLO11 wrapper
│   ├── tracking/            # Track state management
│   ├── zones/               # Zone intrusion logic
│   ├── alerts/              # Alert engine + notifiers
│   ├── visualization/       # Frame annotation
│   ├── pipeline.py          # Main processing loop
│   └── main.py              # CLI entry point
├── tests/
├── run.py                   # Root launcher
├── requirements.txt
└── .env.example             # Email/webhook credentials
```

## Quick Start

### 1. Install dependencies

```bash
cd "Smart Surveilance System"
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Configure your camera

Edit `config/cameras.yaml`:

```yaml
default_camera: camera_01

cameras:
  camera_01:
    name: Back Door Camera
    source: 0                  # 0 = webcam, or path/RTSP URL
```

### 3. Define monitoring zones

Edit `config/zones.json`, or use the calibration tool:

```bash
python scripts/calibrate_zones.py --camera camera_01 --zone-id back_door --label "Back Door Zone"
```

Click polygon corners on the camera frame, then press **s** to save.

### 4. Run surveillance

```bash
python run.py
```

Press **q** to quit. Optional flags:

```bash
python run.py --camera camera_01 --no-display --save
```

## How It Works

Based on the [Ultralytics smart surveillance pipeline](https://www.ultralytics.com/blog/smart-surveillance-ultralytics-yolo11#how-real-time-threat-detection-with-yolo11-works):

1. **Capture** — Live footage from your camera
2. **Detect** — YOLO11 identifies people, vehicles, animals per frame
3. **Track** — Each object gets a unique ID across frames
4. **Zone check** — Alerts only when target classes enter defined polygons
5. **Notify** — Console/email/webhook with annotated snapshot

## Alert Configuration

Edit `config/alerts.yaml`:

| Setting | Default | Description |
|---------|---------|-------------|
| `detection_threshold.count` | 3 | Detections needed before alert |
| `detection_threshold.window_seconds` | 5.0 | Time window for threshold |
| `cooldown_seconds` | 30.0 | Min gap between repeat alerts |
| `loitering_seconds` | 15.0 | Dwell time before loitering alert |
| `channels.email` | false | Enable email notifications |

### Email setup

Copy `.env.example` to `.env` and fill in SMTP credentials:

```bash
copy .env.example .env
```

Set `channels.email: true` in `config/alerts.yaml`.

## Target Classes

COCO class IDs in `config/settings.yaml`:

| ID | Class |
|----|-------|
| 0 | person |
| 2 | car |
| 16 | dog |
| 17 | cat |

Default monitors **person only** (class 0) to avoid pet false alarms.

## Testing

```bash
python -m pytest tests/ -v
```

## License

Built with [Ultralytics YOLO11](https://github.com/ultralytics/ultralytics). Review Ultralytics licensing for commercial use.

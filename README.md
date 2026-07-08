# YeAnXing: Elderly Nighttime Bed-Exit Risk Protection System Based on RDK X5

## Overview

YeAnXing is a prototype system for elderly nighttime safety monitoring. It uses an RDK X5 board, bed pressure sensing, relay-controlled LED strip lighting, USB audio prompts, and a binocular camera to detect bed-exit events, provide path lighting, play staged voice reminders, record events, and assist risk assessment through visual behavior detection.

## Main Features

- Bed pressure sensing for bed-exit and return-to-bed events.
- Relay-based control of a 12V LED strip for nighttime path lighting.
- USB speaker prompts for the elderly user and staff-side alerts.
- ROS2 image subscription and YOLO-based visual behavior detection.
- Low-light fallback logic for suspected fall risk.
- Flask dashboard for real-time system state, event logs, snapshots, and staff acknowledgement.

## Repository Structure

```text
.
├── main.py                    # Main control program
├── dashboard_server.py        # Flask dashboard
├── vision_behavior.py         # ROS2 image subscriber and YOLO behavior detection
├── vision_fall_referee.py     # Low-light fall-risk fallback module
├── vision_channel_fallback.py # Channel-area visual fallback module
├── vision_snapshot.py         # Snapshot helper
├── audio/                     # Voice prompt files
├── models/                    # Vision model weights
├── scripts/                   # Start/stop scripts
├── docs/                      # Code and hardware notes
├── requirements.txt           # Python dependencies
└── LICENSE                    # Open-source license
```

## Environment

- RDK X5
- TogetherROS / ROS2 Humble
- Python 3
- Binocular MIPI camera
- 12V LED strip with relay module
- Bed pressure sensor
- USB speaker

## Quick Start

```bash
chmod +x scripts/*.sh
bash scripts/start_all.sh
```

Stop all modules:

```bash
bash scripts/stop_all.sh
```

Camera launch command verified on RDK X5:

```bash
source /opt/tros/humble/setup.bash
ros2 launch mipi_cam mipi_cam_dual_channel_websocket.launch.py mipi_rotation:=90.0 mipi_cal_rotation:=90.0
```

Dashboard address:

```text
http://RDK_IP:5000
```

Camera web page:

```text
http://RDK_IP:8000/TogetherROS/
```

## Notes

This repository is intended for competition demonstration and prototype verification. Hardware wiring, camera placement, ROI parameters, GPIO lines, and audio reminders should be adjusted according to the actual deployment environment.

#!/bin/bash

# 启动 RDK X5 双目摄像头网页服务
set -e
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_DIR"
source /opt/tros/humble/setup.bash
ros2 launch mipi_cam mipi_cam_dual_channel_websocket.launch.py mipi_rotation:=90.0 mipi_cal_rotation:=90.0

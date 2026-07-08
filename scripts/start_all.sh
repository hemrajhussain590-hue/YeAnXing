#!/bin/bash

# 夜安行一键启动脚本：摄像头、视觉、主控制、网页看板
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR" "$PROJECT_DIR/snapshots" "$PROJECT_DIR/reports" "$PROJECT_DIR/vision_debug"
cd "$PROJECT_DIR"

echo "[1/5] 清理旧进程"
pkill -f "mipi_cam_dual_channel_websocket.launch.py" 2>/dev/null || true
pkill -f "vision_behavior.py" 2>/dev/null || true
pkill -f "vision_fall_referee.py" 2>/dev/null || true
pkill -f "vision_channel_fallback.py" 2>/dev/null || true
pkill -f "main.py" 2>/dev/null || true
pkill -f "dashboard_server.py" 2>/dev/null || true
sleep 1

echo "[2/5] 启动摄像头"
nohup bash "$PROJECT_DIR/scripts/start_camera.sh" > "$LOG_DIR/camera.log" 2>&1 &
sleep 6

echo "[3/5] 启动视觉检测"
source /opt/tros/humble/setup.bash
nohup python3 vision_behavior.py > "$LOG_DIR/vision_behavior.log" 2>&1 &
nohup python3 vision_fall_referee.py > "$LOG_DIR/vision_fall_referee.log" 2>&1 &
nohup python3 vision_channel_fallback.py > "$LOG_DIR/vision_channel_fallback.log" 2>&1 &

echo "[4/5] 启动主控制程序"
nohup python3 main.py > "$LOG_DIR/main.log" 2>&1 &

echo "[5/5] 启动网页看板"
nohup python3 dashboard_server.py > "$LOG_DIR/dashboard.log" 2>&1 &

RDK_IP="$(hostname -I | awk '{print $1}')"
echo "======================================"
echo "夜安行系统已启动"
echo "网页看板：http://$RDK_IP:5000"
echo "摄像头网页：http://$RDK_IP:8000/TogetherROS/"
echo "日志目录：$LOG_DIR"
echo "======================================"

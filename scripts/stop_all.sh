#!/bin/bash

# 夜安行一键停止脚本
set -euo pipefail

echo "正在停止夜安行相关进程..."
pkill -f "mipi_cam_dual_channel_websocket.launch.py" 2>/dev/null || true
pkill -f "vision_behavior.py" 2>/dev/null || true
pkill -f "vision_fall_referee.py" 2>/dev/null || true
pkill -f "vision_channel_fallback.py" 2>/dev/null || true
pkill -f "main.py" 2>/dev/null || true
pkill -f "dashboard_server.py" 2>/dev/null || true
pkill -f "aplay" 2>/dev/null || true
sleep 1

gpioset gpiochip4 3=0 2>/dev/null || true

echo "已执行停止命令。"
ps -ef | grep -E "mipi_cam|vision_behavior.py|vision_fall_referee.py|vision_channel_fallback.py|main.py|dashboard_server.py" | grep -v grep || true

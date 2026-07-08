#!/bin/bash

# 启动视觉行为检测与跌倒兜底判断模块
set -e
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR" "$PROJECT_DIR/vision_debug"
cd "$PROJECT_DIR"
source /opt/tros/humble/setup.bash
nohup python3 vision_behavior.py > "$LOG_DIR/vision_behavior.log" 2>&1 &
nohup python3 vision_fall_referee.py > "$LOG_DIR/vision_fall_referee.log" 2>&1 &
nohup python3 vision_channel_fallback.py > "$LOG_DIR/vision_channel_fallback.log" 2>&1 &
echo "视觉模块已启动，日志目录：$LOG_DIR"

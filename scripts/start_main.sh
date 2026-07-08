#!/bin/bash

# 启动床压、灯带、语音、事件记录主控制程序
set -e
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR" "$PROJECT_DIR/snapshots" "$PROJECT_DIR/reports"
cd "$PROJECT_DIR"
nohup python3 main.py > "$LOG_DIR/main.log" 2>&1 &
echo "主控制程序已启动，日志：$LOG_DIR/main.log"

#!/bin/bash

# 启动网页看板
set -e
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR"
cd "$PROJECT_DIR"
nohup python3 dashboard_server.py > "$LOG_DIR/dashboard.log" 2>&1 &
echo "网页看板已启动： http://RDK_IP:5000"
echo "日志：$LOG_DIR/dashboard.log"

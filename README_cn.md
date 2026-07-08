# 夜安行：基于 RDK X5 的老人夜间起床风险防护系统

## 项目简介

本项目面向老人夜间起身、离床、返回和异常久未回床等场景，基于 RDK X5、床压传感器、继电器灯带、USB 扬声器和双目摄像头，构建一套夜间起床风险防护原型系统。系统通过床压状态判断老人是否离床，通过灯带进行路径照明，通过语音进行分级提醒，并结合视觉检测结果辅助判断人员状态和疑似跌倒风险。

## 核心功能

1. 床压传感器检测离床与回床状态。
2. 继电器控制 12V 灯带，实现夜间路径照明。
3. USB 扬声器播放老人端提醒和工作人员端提醒。
4. 双目摄像头获取夜间场景图像，视觉模块输出人员、行为和风险状态。
5. 网页看板实时显示床压、灯带、视觉风险、事件日志和确认按钮。
6. 事件记录保存离床、回床、提醒、确认和风险变化等关键信息。

## 代码结构

```text
.
├── main.py                    # 主控制程序：床压、灯带、语音、日志、看板状态
├── dashboard_server.py        # Flask 网页看板
├── vision_behavior.py         # ROS2 图像订阅与 YOLO 行为检测
├── vision_fall_referee.py     # 暗光跌倒兜底判断
├── vision_channel_fallback.py # 通道区域视觉兜底检测
├── vision_snapshot.py         # 关键事件截图辅助脚本
├── audio/                     # 语音提示文件
├── models/                    # 视觉模型权重
├── scripts/                   # 启动和停止脚本
├── docs/                      # 代码结构和硬件说明
├── requirements.txt           # Python 依赖说明
└── LICENSE                    # 开源协议
```

## 运行环境

- RDK X5
- TogetherROS / ROS2 Humble 环境
- Python 3
- 双目 MIPI 摄像头
- 12V 灯带与继电器模块
- 床压传感器模块
- USB 扬声器

## 快速启动

进入项目目录后执行：

```bash
chmod +x scripts/*.sh
bash scripts/start_all.sh
```

单独启动摄像头：

```bash
bash scripts/start_camera.sh
```

单独启动视觉模块：

```bash
bash scripts/start_vision.sh
```

单独启动主控制程序：

```bash
bash scripts/start_main.sh
```

单独启动网页看板：

```bash
bash scripts/start_dashboard.sh
```

停止全部程序：

```bash
bash scripts/stop_all.sh
```

## 摄像头启动命令

本项目在 RDK X5 上验证过的双目摄像头启动命令如下：

```bash
source /opt/tros/humble/setup.bash
ros2 launch mipi_cam mipi_cam_dual_channel_websocket.launch.py mipi_rotation:=90.0 mipi_cal_rotation:=90.0
```

## 网页访问

系统启动后，在同一局域网浏览器中访问：

```text
http://RDK_IP:5000
```

摄像头网页通常访问：

```text
http://RDK_IP:8000/TogetherROS/
```

## 说明

本仓库为比赛展示和原型验证代码，重点展示老人夜间起床防护的感知、决策、执行和记录流程。实际部署时需要根据现场床体、灯带位置、摄像头安装角度和传感器接线对参数进行调整。

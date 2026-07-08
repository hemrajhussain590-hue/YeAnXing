PERSON_CLASS_ID = 0
GENERIC_FALL_MIN_CONF = 0.12
GENERIC_FALL_STABLE_SECONDS = 1.0
GENERIC_FALL_ASPECT_RATIO = 1.20
PERSON_CLASS_NAME = "person"
USE_GENERIC_PERSON_MODEL = False
FALL_STABLE_SECONDS = 1.5
FALL_CONF_THRESHOLD = 0.25
DEBUG_SAVE_INTERVAL = 0.8
import json
import math
import os
import time
from datetime import datetime

# ==============================
# 视觉加速 ROI 配置
# 说明：当前演示场地主要监测左侧桌椅、中央蓝垫和老人返回路径；
#      右侧货架区域不参与 YOLO 识别，提高速度。
# ==============================
VISION_FAST_ROI_ENABLE = True
VISION_USE_UPPER_HALF_WHEN_STACKED = True

ROI_X1_RATIO = 0.00
ROI_Y1_RATIO = 0.00
ROI_X2_RATIO = 1.00
ROI_Y2_RATIO = 1.00


import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CompressedImage
from ultralytics import YOLO


# ==============================
# 1. 项目路径配置
# 作用：统一管理模型、视觉状态、调试图片输出路径
# ==============================

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(PROJECT_DIR, "models", "ok.pt")
VISION_STATE_FILE = os.path.join(PROJECT_DIR, "vision_state.json")
VISION_DEBUG_DIR = os.path.join(PROJECT_DIR, "vision_debug")
DEBUG_IMAGE_PATH = os.path.join(VISION_DEBUG_DIR, "vision_behavior_latest.jpg")


# ==============================
# 2. ROS 图像话题配置
# 作用：订阅 RDK X5 双目摄像头合成 JPEG 图像
# ==============================

IMAGE_TOPIC = "/image_combine_jpeg"


# ==============================
# 3. 图像选择配置
# 作用：选择用于检测的摄像头画面
# ==============================

FRAME_SELECT_MODE = "roi"
# ==============================
# 拍摄场地 ROI 区域
# 作用：只截取老人活动区域，放大检测目标
# 说明：当前场地蓝色垫子和老人主要在画面右中部
# ==============================

ROI_X1 = 560
ROI_Y1 = 120
ROI_X2 = 1120
ROI_Y2 = 430
# 可选值：
# full   ：使用完整上下双目合成图像
# top    ：只使用上半幅摄像头画面
# bottom ：只使用下半幅摄像头画面
# left   ：只使用左半幅画面
# right  ：只使用右半幅画面


# ==============================
# 4. YOLO 推理参数配置
# 作用：控制模型置信度、输入尺寸、处理频率
# ==============================

CONF_THRESHOLD = 0.05
YOLO_IMAGE_SIZE = 768
PROCESS_INTERVAL = 0.55


# ==============================
# 5. 行为判断阈值配置
# 作用：判断移动、静止、疑似跌倒
# ==============================

MOVE_PIXEL_THRESHOLD = 25.0
ABNORMAL_STILL_SECONDS = 12.0
NO_PERSON_RISK_SECONDS = 6.0
FALL_CONFIRM_SECONDS = 3.0

GEOMETRY_FALL_ASPECT_RATIO = 1.55
GEOMETRY_FALL_HEIGHT_RATIO = 0.50


# ==============================
# 6. 风险状态保持配置
# 作用：防止检测结果在 fall / no person 之间频繁跳变
# ==============================

PERSON_LOST_GRACE_SECONDS = 3.0
FALL_MISSING_GRACE_SECONDS = 3.0
FALL_RISK_HOLD_SECONDS = 8.0


# ==============================
# 7. 类别关键词配置
# 作用：兼容不同模型的类别命名
# ==============================

FALL_KEYWORDS = {
    "fall",
    "fallen",
    "fall_down",
    "falldown",
    "lying",
    "lie",
    "sleep",
    "sleeping"
}

NORMAL_PERSON_KEYWORDS = {
    "person",
    "standing",
    "stand",
    "sit",
    "sitting",
    "fine",
    "normal",
    "walking",
    "walk"
}


# ==============================
# 8. 基础工具函数
# 作用：时间、JSON 写入、数值转换
# ==============================

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def select_frame_for_detection(frame):
    """
    视觉检测区域选择：
    1. 如果输入画面是上下拼接的双目画面，优先取上半部分；
    2. 再裁剪现场主要活动区域；
    3. 返回裁剪后的图像给 YOLO，提高识别速度。
    """
    if frame is None:
        return frame

    h, w = frame.shape[:2]
    work = frame

    # 如果画面明显是上下拼接，取上半部分作为检测画面
    if VISION_USE_UPPER_HALF_WHEN_STACKED and h > w * 0.9:
        work = frame[:h // 2, :]
        h, w = work.shape[:2]

    if not VISION_FAST_ROI_ENABLE:
        return work.copy()

    x1 = int(w * ROI_X1_RATIO)
    y1 = int(h * ROI_Y1_RATIO)
    x2 = int(w * ROI_X2_RATIO)
    y2 = int(h * ROI_Y2_RATIO)

    x1 = max(0, min(x1, w - 1))
    y1 = max(0, min(y1, h - 1))
    x2 = max(x1 + 10, min(x2, w))
    y2 = max(y1 + 10, min(y2, h))

    crop = work[y1:y2, x1:x2].copy()
    return crop


def atomic_write_json(path, data):
    tmp_path = path + ".tmp"

    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    os.replace(tmp_path, path)


def normalize_label(label):
    return str(label).strip().lower().replace(" ", "_").replace("-", "_")


def safe_float(value, ndigits=3):
    try:
        return round(float(value), ndigits)
    except Exception:
        return 0.0


def classify_activity_state(label_norm, motion_state, fall_candidate):
    if fall_candidate:
        return "fall", "疑似跌倒"

    if label_norm in {"walking", "walk", "moving"} or motion_state == "moving":
        return "normal_walk", "正常走动"

    if label_norm in {"standing", "stand", "sit", "sitting", "person", "normal", "fine"}:
        return "standing", "站立/坐着"

    if label_norm in {"sleep", "sleeping", "lie", "lying", "fallen", "fall", "fall_down", "falldown"}:
        return "fall", "疑似跌倒"

    if motion_state == "still":
        return "standing", "短暂静止"

    return "unknown", "未知动作"


# ==============================
# 9. 图像选择函数
# 作用：根据配置选择完整图、上半图或下半图
# ==============================

# 该函数已在前文定义，保留注释占位，避免重复定义

# ==============================
# 10. 检测结果解析函数
# 作用：从 YOLO 输出中提取类别、置信度和人体框
# ==============================

def parse_yolo_results(results, model_names, frame_shape):
    detections = []

    if not results:
        return detections

    result = results[0]

    if result.boxes is None:
        return detections

    frame_h, frame_w = frame_shape[:2]

    for box in result.boxes:
        try:
            xyxy = box.xyxy[0].detach().cpu().numpy().tolist()
            cls_id = int(box.cls[0].detach().cpu().item())
            conf = float(box.conf[0].detach().cpu().item())
        except Exception:
            continue

        x1, y1, x2, y2 = xyxy

        x1 = max(0, min(int(x1), frame_w - 1))
        y1 = max(0, min(int(y1), frame_h - 1))
        x2 = max(0, min(int(x2), frame_w - 1))
        y2 = max(0, min(int(y2), frame_h - 1))

        bw = max(1, x2 - x1)
        bh = max(1, y2 - y1)
        area = bw * bh
        cx = x1 + bw / 2.0
        cy = y1 + bh / 2.0

        label = str(model_names.get(cls_id, cls_id))
        label_norm = normalize_label(label)

        aspect_ratio = bw / float(bh)
        height_ratio = bh / float(frame_h)

        model_fall = label_norm in FALL_KEYWORDS
        person_like = model_fall or label_norm in NORMAL_PERSON_KEYWORDS or conf >= CONF_THRESHOLD

        detections.append({
            "label": label,
            "label_norm": label_norm,
            "class_id": cls_id,
            "confidence": conf,
            "bbox": [x1, y1, x2, y2],
            "center": [cx, cy],
            "area": area,
            "aspect_ratio": aspect_ratio,
            "height_ratio": height_ratio,
            "model_fall": model_fall,
            "person_like": person_like
        })

    detections.sort(
        key=lambda item: (item["person_like"], item["confidence"], item["area"]),
        reverse=True
    )

    return detections


def choose_main_detection(detections):
    if not detections:
        return None

    for item in detections:
        if item["person_like"]:
            return item

    return detections[0]


# ==============================
# 11. 几何跌倒候选判断
# 作用：当模型没有直接识别 fall 时，用人体框形态做辅助判断
# ==============================

def judge_geometry_fall(detection):
    if not detection:
        return False, "未检测到人体框"

    aspect_ratio = detection["aspect_ratio"]
    height_ratio = detection["height_ratio"]

    if aspect_ratio >= GEOMETRY_FALL_ASPECT_RATIO and height_ratio <= GEOMETRY_FALL_HEIGHT_RATIO:
        return True, "人体框横向比例异常，疑似躺倒或低位异常"

    return False, "人体框形态未达到疑似跌倒条件"


# ==============================
# 12. 调试图绘制函数
# 作用：保存带检测框和状态文字的视觉调试图
# ==============================

def draw_debug_image(frame, detections, state):
    debug = frame.copy()

    risk_level = int(state.get("vision_risk_level", 0))
    if risk_level >= 3:
        text_color = (0, 0, 255)
        box_color = (0, 0, 255)
    elif risk_level == 2:
        text_color = (0, 165, 255)
        box_color = (0, 165, 255)
    else:
        text_color = (0, 255, 0)
        box_color = (0, 255, 0)

    for item in detections:
        x1, y1, x2, y2 = item["bbox"]
        label = item["label"]
        conf = item["confidence"]

        cv2.rectangle(debug, (x1, y1), (x2, y2), box_color, 2)
        cv2.rectangle(debug, (x1, y1), (x2, y2), box_color, 1)

        cx = int((x1 + x2) / 2)
        cy = int((y1 + y2) / 2)
        cv2.circle(debug, (cx, cy), 5, box_color, -1)
        cv2.circle(debug, (cx, cy), 9, (255, 255, 255), 1)

        text = f"{label} {conf:.2f}"
        cv2.putText(
            debug,
            text,
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            text_color,
            2
        )

    if state.get("person_visible") and detections:
        main_center = detections[0].get("center", [0, 0])
        cx = int(main_center[0])
        cy = int(main_center[1])
        cv2.circle(debug, (cx, cy), 10, box_color, -1)
        cv2.circle(debug, (cx, cy), 16, (255, 255, 255), 2)

    lines = [
        f"visible: {state.get('person_visible')}",
        f"class: {state.get('best_class')} {state.get('best_confidence')}",
        f"motion: {state.get('motion_state')}",
        f"still: {state.get('still_duration')}s",
        f"fall: {state.get('fall_suspected')} {state.get('fall_duration')}s",
        f"activity: {state.get('activity_state')} {state.get('activity_hint')}",
        f"risk: {state.get('vision_risk_level')}",
        f"hint: {state.get('risk_hint')}"
    ]

    y = 24

    for line in lines:
        cv2.putText(
            debug,
            line,
            (12, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2
        )
        y += 24

    return debug


# ==============================
# 13. 视觉行为检测节点
# 作用：订阅图像、运行模型、判断移动/静止/疑似跌倒
# ==============================

class VisionBehaviorNode(Node):
    def __init__(self):
        super().__init__("yeanxing_vision_behavior_node")

        os.makedirs(VISION_DEBUG_DIR, exist_ok=True)

        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"YOLO 模型文件不存在：{MODEL_PATH}")

        self.model = YOLO(MODEL_PATH)
        self.model_names = self.model.names

        self.subscription = self.create_subscription(
            CompressedImage,
            IMAGE_TOPIC,
            self.image_callback,
            10
        )

        self.last_process_time = 0.0
        self.last_center = None
        self.still_start_time = None
        self.fall_start_time = None
        self.no_person_start_time = None
        self.shape_printed = False

        # 风险状态保持变量
        self.last_person_seen_time = None
        self.last_fall_seen_time = None
        self.last_fall_confirm_time = None
        self.last_state = None

        print(f"YOLO 模型加载成功：{MODEL_PATH}")
        print(f"模型类别：{self.model_names}")
        print("夜安行视觉行为检测模块启动")
        print(f"订阅图像话题：{IMAGE_TOPIC}")
        print(f"图像选择模式：{FRAME_SELECT_MODE}")
        print(f"视觉状态输出：{VISION_STATE_FILE}")
        print(f"调试图像输出：{DEBUG_IMAGE_PATH}")
        print("按 Ctrl + C 退出")

        self.write_default_state("视觉模块已启动，等待图像输入")

    def write_default_state(self, hint):
        state = {
            "time": now_text(),
            "person_visible": False,
            "best_class": "",
            "best_confidence": 0.0,
            "bbox": [],
            "center": [],
            "motion_state": "unknown",
            "center_move_pixels": 0.0,
            "still_duration": 0.0,
            "abnormal_still": False,
            "model_fall_detected": False,
            "geometry_fall_candidate": False,
            "fall_candidate": False,
            "fall_duration": 0.0,
            "fall_suspected": False,
            "box_aspect_ratio": 0.0,
            "box_height_ratio": 0.0,
            "vision_risk_level": 0,
            "risk_hint": hint,
            "activity_state": "no_person",
            "activity_hint": hint,
            "frame_select_mode": FRAME_SELECT_MODE,
            "debug_image": DEBUG_IMAGE_PATH
        }

        atomic_write_json(VISION_STATE_FILE, state)

    def image_callback(self, msg):
        now = time.time()

        if now - self.last_process_time < PROCESS_INTERVAL:
            return

        self.last_process_time = now

        frame = self.decode_compressed_image(msg)

        if frame is None:
            self.write_default_state("图像解码失败")
            return

        if not self.shape_printed:
            print(f"原始图像尺寸：{frame.shape}")
            self.shape_printed = True

        detect_frame = select_frame_for_detection(frame)

        state, detections = self.process_frame(detect_frame, now)

        debug = draw_debug_image(detect_frame, detections, state)
        cv2.imwrite(DEBUG_IMAGE_PATH, debug)

        atomic_write_json(VISION_STATE_FILE, state)

        self.print_state(state)

    def decode_compressed_image(self, msg):
        try:
            data = np.frombuffer(msg.data, dtype=np.uint8)
            frame = cv2.imdecode(data, cv2.IMREAD_COLOR)
            return frame
        except Exception as e:
            print(f"图像解码异常：{e}")
            return None

    def process_frame(self, frame, now):
        try:
            results = self.model.predict(
                frame,
                imgsz=YOLO_IMAGE_SIZE,
                conf=CONF_THRESHOLD,
                verbose=False
            )
        except Exception as e:
            print(f"YOLO 推理异常：{e}")
            return self.build_no_person_state(now, "YOLO 推理异常"), []

        detections = parse_yolo_results(results, self.model_names, frame.shape)
        main_det = choose_main_detection(detections)

        if main_det is None:
            return self.build_no_person_state(now, "画面中暂未检测到人体，可能离开画面或被遮挡"), detections

        person_visible = True
        self.no_person_start_time = None
        self.last_person_seen_time = now

        center = main_det["center"]
        motion_state, move_pixels, still_duration, abnormal_still = self.update_motion_state(center, now)

        model_fall_detected = bool(main_det["model_fall"])
        geometry_fall_candidate, geometry_hint = judge_geometry_fall(main_det)

        fall_candidate = model_fall_detected or geometry_fall_candidate
        fall_duration, fall_suspected = self.update_fall_state(fall_candidate, now)

        risk_level, risk_hint = self.judge_risk(
            now=now,
            person_visible=person_visible,
            motion_state=motion_state,
            abnormal_still=abnormal_still,
            model_fall_detected=model_fall_detected,
            geometry_fall_candidate=geometry_fall_candidate,
            fall_suspected=fall_suspected,
            geometry_hint=geometry_hint
        )

        activity_state, activity_hint = classify_activity_state(
            main_det["label_norm"],
            motion_state,
            fall_candidate
        )

        state = {
            "time": now_text(),
            "person_visible": person_visible,
            "best_class": main_det["label"],
            "best_confidence": safe_float(main_det["confidence"]),
            "bbox": main_det["bbox"],
            "center": [safe_float(center[0]), safe_float(center[1])],
            "motion_state": motion_state,
            "center_move_pixels": safe_float(move_pixels),
            "still_duration": safe_float(still_duration, 1),
            "abnormal_still": abnormal_still,
            "model_fall_detected": model_fall_detected,
            "geometry_fall_candidate": geometry_fall_candidate,
            "fall_candidate": fall_candidate,
            "fall_duration": safe_float(fall_duration, 1),
            "fall_suspected": fall_suspected,
            "box_aspect_ratio": safe_float(main_det["aspect_ratio"], 2),
            "box_height_ratio": safe_float(main_det["height_ratio"], 2),
            "vision_risk_level": risk_level,
            "risk_hint": risk_hint,
            "activity_state": activity_state,
            "activity_hint": activity_hint,
            "frame_select_mode": FRAME_SELECT_MODE,
            "debug_image": DEBUG_IMAGE_PATH
        }

        self.last_state = state
        return state, detections

    def build_no_person_state(self, now, hint):
        self.last_center = None
        self.still_start_time = None

        if self.no_person_start_time is None:
            self.no_person_start_time = now

        no_person_duration = now - self.no_person_start_time

        recent_person_lost = False
        if self.last_person_seen_time is not None:
            recent_person_lost = (now - self.last_person_seen_time) <= PERSON_LOST_GRACE_SECONDS

        recent_fall_confirmed = False
        fall_hold_remaining = 0.0

        if self.last_fall_confirm_time is not None:
            since_fall_confirmed = now - self.last_fall_confirm_time
            recent_fall_confirmed = since_fall_confirmed <= FALL_RISK_HOLD_SECONDS
            fall_hold_remaining = max(0.0, FALL_RISK_HOLD_SECONDS - since_fall_confirmed)

        if recent_fall_confirmed:
            risk_level = 3
            risk_hint = f"刚确认疑似跌倒，短时画面丢失，继续保持三级风险（保持{fall_hold_remaining:.1f}秒）"
            fall_suspected = True
            fall_duration = 0.0

        elif recent_person_lost:
            if self.last_state:
                risk_level = max(1, int(self.last_state.get("vision_risk_level", 1)))
                risk_hint = "短时未检测到人体，保持上一视觉状态，避免误降级"
            else:
                risk_level = 1
                risk_hint = "短时未检测到人体，继续观察"

            fall_suspected = False
            fall_duration = 0.0

        elif no_person_duration >= NO_PERSON_RISK_SECONDS:
            risk_level = 2
            risk_hint = "长时间未检测到人体，可能离开画面或被遮挡"
            fall_suspected = False
            fall_duration = 0.0

        else:
            risk_level = 1
            risk_hint = hint
            fall_suspected = False
            fall_duration = 0.0

        state = {
            "time": now_text(),
            "person_visible": False,
            "best_class": "",
            "best_confidence": 0.0,
            "bbox": [],
            "center": [],
            "motion_state": "unknown",
            "center_move_pixels": 0.0,
            "still_duration": 0.0,
            "abnormal_still": False,
            "model_fall_detected": False,
            "geometry_fall_candidate": False,
            "fall_candidate": False,
            "fall_duration": safe_float(fall_duration, 1),
            "fall_suspected": fall_suspected,
            "box_aspect_ratio": 0.0,
            "box_height_ratio": 0.0,
            "vision_risk_level": risk_level,
            "risk_hint": risk_hint,
            "activity_state": "no_person",
            "activity_hint": hint,
            "frame_select_mode": FRAME_SELECT_MODE,
            "debug_image": DEBUG_IMAGE_PATH
        }

        self.last_state = state
        return state

    def update_motion_state(self, center, now):
        if self.last_center is None:
            self.last_center = center
            self.still_start_time = now
            return "unknown", 0.0, 0.0, False

        dx = center[0] - self.last_center[0]
        dy = center[1] - self.last_center[1]
        move_pixels = math.sqrt(dx * dx + dy * dy)

        self.last_center = center

        if move_pixels >= MOVE_PIXEL_THRESHOLD:
            self.still_start_time = now
            return "moving", move_pixels, 0.0, False

        if self.still_start_time is None:
            self.still_start_time = now

        still_duration = now - self.still_start_time
        abnormal_still = still_duration >= ABNORMAL_STILL_SECONDS

        return "still", move_pixels, still_duration, abnormal_still

    def update_fall_state(self, fall_candidate, now):
        if fall_candidate:
            self.last_fall_seen_time = now

            if self.fall_start_time is None:
                self.fall_start_time = now

            fall_duration = now - self.fall_start_time
            fall_suspected = fall_duration >= FALL_CONFIRM_SECONDS

            if fall_suspected:
                self.last_fall_confirm_time = now

            return fall_duration, fall_suspected

        if self.fall_start_time is not None and self.last_fall_seen_time is not None:
            missing_seconds = now - self.last_fall_seen_time

            if missing_seconds <= FALL_MISSING_GRACE_SECONDS:
                fall_duration = now - self.fall_start_time
                fall_suspected = fall_duration >= FALL_CONFIRM_SECONDS

                if fall_suspected:
                    self.last_fall_confirm_time = now

                return fall_duration, fall_suspected

        self.fall_start_time = None
        return 0.0, False

    def judge_risk(
        self,
        now,
        person_visible,
        motion_state,
        abnormal_still,
        model_fall_detected,
        geometry_fall_candidate,
        fall_suspected,
        geometry_hint
    ):
        if fall_suspected:
            return 3, "疑似跌倒，建议立即查看"

        if self.last_fall_confirm_time is not None:
            since_fall_confirmed = now - self.last_fall_confirm_time
            if since_fall_confirmed <= FALL_RISK_HOLD_SECONDS:
                remain = FALL_RISK_HOLD_SECONDS - since_fall_confirmed
                return 3, f"跌倒风险保持中，继续保持三级风险（保持{remain:.1f}秒）"

        if model_fall_detected:
            return 2, "模型检测到跌倒候选，正在连续确认"

        if geometry_fall_candidate:
            return 2, geometry_hint

        if abnormal_still:
            return 2, "检测到人体长时间停留不动，建议关注"

        if motion_state == "moving":
            return 0, "检测到正常走动，视觉状态正常"

        if motion_state == "still":
            return 1, "检测到人体短暂停留，继续观察"

        if person_visible:
            return 0, "检测到人体，正在建立运动状态"

        return 1, "暂未检测到人体，继续观察"

    def print_state(self, state):
        print(
            f"[{state['time']}] "
            f"看到人={state['person_visible']} "
            f"类别={state['best_class']}({state['best_confidence']}) "
            f"运动={state['motion_state']} "
            f"跌倒候选={state['fall_candidate']} "
            f"跌倒确认={state['fall_suspected']}({state['fall_duration']}s) "
            f"静止={state['still_duration']}s "
            f"动作={state.get('activity_state')}({state.get('activity_hint')}) "
            f"视觉风险={state['vision_risk_level']}级 "
            f"{state['risk_hint']}"
        )


# ==============================
# 14. 主函数
# 作用：启动 ROS2 视觉行为检测节点
# ==============================

def main():
    rclpy.init()
    node = None

    try:
        node = VisionBehaviorNode()
        rclpy.spin(node)

    except KeyboardInterrupt:
        print()
        print("视觉行为检测模块已停止")

    finally:
        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()

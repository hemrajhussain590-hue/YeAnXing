import json
import os
import time
from datetime import datetime

import cv2
import numpy as np


# ==============================
# 1. 路径配置
# 作用：读取视觉调试图，输出兜底检测图和 vision_state.json
# ==============================

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

VISION_DEBUG_LATEST = os.path.join(PROJECT_DIR, "vision_debug", "vision_behavior_latest.jpg")
FALLBACK_DEBUG_LATEST = os.path.join(PROJECT_DIR, "vision_debug", "channel_fallback_latest.jpg")
VISION_STATE_FILE = os.path.join(PROJECT_DIR, "vision_state.json")
LOG_FILE = os.path.join(PROJECT_DIR, "logs", "vision_channel_fallback.log")


# ==============================
# 2. 通道兜底检测参数
# 作用：针对当前两条灯带之间的老人跌倒场景
# ==============================

LOOP_INTERVAL = 0.30
DEBUG_WRITE_INTERVAL = 1.20

# 双目上下拼接时，只处理上半幅
USE_UPPER_HALF_IF_STACKED = True

# 通道 ROI，当前覆盖两条灯带中间及人体可能躺倒区域
ROI_X1_RATIO = 0.05
ROI_Y1_RATIO = 0.28
ROI_X2_RATIO = 0.95
ROI_Y2_RATIO = 0.92

# 暗色身体轮廓阈值。值越大，越容易把黑裤子、头发、阴影识别出来
DARK_GRAY_THRESHOLD = 120

# 横向跌倒轮廓条件
MIN_BOX_WIDTH_RATIO = 0.18
MIN_BOX_HEIGHT_RATIO = 0.025
MAX_BOX_HEIGHT_RATIO = 0.38
MIN_ASPECT_RATIO = 1.40
MIN_CONTOUR_AREA = 700

# 必须连续检测到这么久，才确认疑似跌倒
FALLBACK_STABLE_SECONDS = 0.9

# 如果连续丢失超过该时间，清空兜底状态
FALLBACK_LOST_RESET_SECONDS = 1.0


# ==============================
# 3. 工具函数
# ==============================

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    line = f"[{now_text()}] {msg}"
    print(line)

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def atomic_write_json(path, data):
    tmp_path = path + ".tmp"

    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    os.replace(tmp_path, path)


def load_image():
    if not os.path.exists(VISION_DEBUG_LATEST):
        return None

    frame = cv2.imread(VISION_DEBUG_LATEST)

    if frame is None:
        return None

    return frame


# ==============================
# 4. 画面预处理
# 作用：去掉上下拼接、裁剪通道区域、增强暗光对比
# ==============================

def prepare_frame(frame):
    h, w = frame.shape[:2]
    work = frame

    # 如果是上下拼接画面，取上半部分
    if USE_UPPER_HALF_IF_STACKED and h > w * 0.9:
        work = frame[:h // 2, :]
        h, w = work.shape[:2]

    x1 = int(w * ROI_X1_RATIO)
    y1 = int(h * ROI_Y1_RATIO)
    x2 = int(w * ROI_X2_RATIO)
    y2 = int(h * ROI_Y2_RATIO)

    x1 = max(0, min(x1, w - 1))
    y1 = max(0, min(y1, h - 1))
    x2 = max(x1 + 10, min(x2, w))
    y2 = max(y1 + 10, min(y2, h))

    roi = work[y1:y2, x1:x2].copy()

    return work, roi, (x1, y1, x2, y2)


def enhance_low_light(frame):
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    l2 = clahe.apply(l)

    lab2 = cv2.merge((l2, a, b))
    enhanced = cv2.cvtColor(lab2, cv2.COLOR_LAB2BGR)

    return enhanced


# ==============================
# 5. 横向轮廓检测
# 作用：检测通道内是否存在横向躺倒人体轮廓
# ==============================

def detect_horizontal_fall(frame):
    base, roi, offset = prepare_frame(frame)
    ox1, oy1, ox2, oy2 = offset

    debug = base.copy()
    roi_h, roi_w = roi.shape[:2]

    enhanced = enhance_low_light(roi)
    gray = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)

    # 暗色区域：黑裤子、头发、阴影
    dark_mask = cv2.inRange(gray, 0, DARK_GRAY_THRESHOLD)

    # 去掉非常亮的灯带区域，避免灯带形成长条误检
    hsv = cv2.cvtColor(enhanced, cv2.COLOR_BGR2HSV)
    v = hsv[:, :, 2]
    bright_mask = cv2.inRange(v, 215, 255)
    bright_mask = cv2.dilate(bright_mask, np.ones((9, 9), np.uint8), iterations=1)

    mask = cv2.bitwise_and(dark_mask, cv2.bitwise_not(bright_mask))

    # 边缘辅助：让白色衣服边界也参与轮廓
    edges = cv2.Canny(gray, 35, 120)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8), iterations=1)

    combined = cv2.bitwise_or(mask, edges)

    # 形态学闭运算：把裤子、上衣、头部附近区域连起来
    kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (23, 9))
    combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel_close, iterations=2)

    kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel_open, iterations=1)

    contours, _ = cv2.findContours(combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    candidates = []

    for c in contours:
        area = cv2.contourArea(c)
        if area < MIN_CONTOUR_AREA:
            continue

        x, y, w, h = cv2.boundingRect(c)

        if h <= 0:
            continue

        aspect = w / float(h)
        width_ratio = w / float(roi_w)
        height_ratio = h / float(roi_h)

        if width_ratio < MIN_BOX_WIDTH_RATIO:
            continue

        if height_ratio < MIN_BOX_HEIGHT_RATIO or height_ratio > MAX_BOX_HEIGHT_RATIO:
            continue

        if aspect < MIN_ASPECT_RATIO:
            continue

        # 过滤贴近 ROI 顶部的墙面、门、桌子边缘
        if y < roi_h * 0.12:
            continue

        score = area * aspect * width_ratio

        candidates.append({
            "x": x + ox1,
            "y": y + oy1,
            "w": w,
            "h": h,
            "area": area,
            "aspect": aspect,
            "width_ratio": width_ratio,
            "height_ratio": height_ratio,
            "score": score
        })

    candidates.sort(key=lambda item: item["score"], reverse=True)

    found = len(candidates) > 0
    best = candidates[0] if found else None

    # 画 ROI
    cv2.rectangle(debug, (ox1, oy1), (ox2, oy2), (255, 255, 0), 2)

    if found:
        x, y, w, h = best["x"], best["y"], best["w"], best["h"]

        cv2.rectangle(debug, (x, y), (x + w, y + h), (0, 0, 255), 3)
        cv2.putText(
            debug,
            f"fallback_fall aspect={best['aspect']:.2f}",
            (x, max(20, y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (0, 0, 255),
            2
        )

    return found, best, debug


# ==============================
# 6. 写入视觉状态
# 作用：检测到跌倒兜底后，覆盖 vision_state.json，给主程序触发红色报警
# ==============================

def write_fallback_state(best, stable_seconds):
    confidence = 0.80

    if best:
        confidence = min(
            0.95,
            0.55
            + min(best["aspect"] / 5.0, 0.25)
            + min(best["width_ratio"], 0.15)
        )

    state = {
        "time": now_text(),
        "source": "channel_fallback",
        "available": True,
        "stale": False,

        "person_visible": True,
        "best_class": "fall_fallback",
        "best_confidence": round(confidence, 3),

        "motion_state": "fall",
        "still_duration": round(stable_seconds, 1),

        "fall_candidate": True,
        "fall_suspected": True,

        "vision_risk_level": 3,
        "risk_hint": "通道横向轮廓兜底检测：两条灯带之间检测到持续横向躺倒人体轮廓，判定疑似跌倒",

        "fallback_found": True,
        "fallback_stable_seconds": round(stable_seconds, 1),
        "fallback_box": best
    }

    atomic_write_json(VISION_STATE_FILE, state)


# ==============================
# 7. 主循环
# 作用：持续监测最新视觉调试图
# ==============================

def main():
    os.makedirs(os.path.join(PROJECT_DIR, "vision_debug"), exist_ok=True)
    os.makedirs(os.path.join(PROJECT_DIR, "logs"), exist_ok=True)

    log("通道横向轮廓兜底检测启动")
    log(f"读取图像：{VISION_DEBUG_LATEST}")
    log(f"输出图像：{FALLBACK_DEBUG_LATEST}")

    fall_start_time = None
    last_found_time = None
    last_print_time = 0
    last_debug_write_time = 0

    while True:
        frame = load_image()

        if frame is None:
            time.sleep(LOOP_INTERVAL)
            continue

        found, best, debug = detect_horizontal_fall(frame)

        current_time = time.time()

        if found:
            if fall_start_time is None:
                fall_start_time = current_time

            last_found_time = current_time
            stable_seconds = current_time - fall_start_time

            if stable_seconds >= FALLBACK_STABLE_SECONDS:
                write_fallback_state(best, stable_seconds)

                cv2.putText(
                    debug,
                    f"FALLBACK FALL CONFIRMED {stable_seconds:.1f}s",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.85,
                    (0, 0, 255),
                    3
                )

            else:
                cv2.putText(
                    debug,
                    f"fallback candidate {stable_seconds:.1f}s",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.85,
                    (0, 165, 255),
                    3
                )

        else:
            if last_found_time is None or current_time - last_found_time > FALLBACK_LOST_RESET_SECONDS:
                fall_start_time = None

            cv2.putText(
                debug,
                "fallback no horizontal fall",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.85,
                (0, 255, 0),
                3
            )

        if current_time - last_debug_write_time >= DEBUG_WRITE_INTERVAL:
            max_w = 960
            h, w = debug.shape[:2]
            if w > max_w:
                scale = max_w / float(w)
                debug_out = cv2.resize(debug, (max_w, int(h * scale)))
            else:
                debug_out = debug

            cv2.imwrite(
                FALLBACK_DEBUG_LATEST,
                debug_out,
                [cv2.IMWRITE_JPEG_QUALITY, 65]
            )
            last_debug_write_time = current_time

        if current_time - last_print_time >= 1.0:
            if found:
                log(
                    f"found=True stable={0 if fall_start_time is None else current_time - fall_start_time:.1f}s "
                    f"aspect={best['aspect']:.2f} width_ratio={best['width_ratio']:.2f} area={best['area']:.0f}"
                )
            else:
                log("found=False")
            last_print_time = current_time

        time.sleep(LOOP_INTERVAL)


if __name__ == "__main__":
    main()


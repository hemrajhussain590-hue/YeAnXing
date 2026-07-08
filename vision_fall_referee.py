import json
import os
import time
from datetime import datetime

import cv2
import numpy as np


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

VISION_STATE_FILE = os.path.join(PROJECT_DIR, "vision_state.json")
RAW_IMAGE_FILE = os.path.join(PROJECT_DIR, "vision_debug", "vision_behavior_latest.jpg")
FINAL_IMAGE_FILE = os.path.join(PROJECT_DIR, "vision_debug", "vision_fall_referee_latest.jpg")

LOOP_INTERVAL = 0.12

# 只看地面通道区域，避开上方墙面、海报、柜子
ROI_X1_RATIO = 0.08
ROI_Y1_RATIO = 0.38
ROI_X2_RATIO = 0.92
ROI_Y2_RATIO = 0.86

# 暗光横躺人体检测参数
DARK_GRAY_THRESHOLD = 165
EDGE_LOW = 18
EDGE_HIGH = 95

MIN_MASK_PIXELS = 420
MIN_AREA = 420
MIN_WIDTH_RATIO = 0.13
MIN_HEIGHT_RATIO = 0.020
MAX_HEIGHT_RATIO = 0.62
MIN_ASPECT_RATIO = 1.05

FALL_STABLE_SECONDS = 0.30
LOST_RESET_SECONDS = 0.60


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def read_json(path):
    try:
        if not os.path.exists(path):
            return {}
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def model_says_upright(state):
    cls = str(state.get("best_class", state.get("class", ""))).lower()
    motion = str(state.get("motion_state", state.get("motion", ""))).lower()
    activity = str(state.get("activity", "")).lower()

    return (
        "standing" in cls
        or cls == "stand"
        or "walking" in cls
        or "walk" in cls
        or "moving" in motion
        or "walk" in motion
        or "normal_walk" in activity
    )


def enhance_dark(frame):
    try:
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
        l2 = clahe.apply(l)
        lab2 = cv2.merge((l2, a, b))
        out = cv2.cvtColor(lab2, cv2.COLOR_LAB2BGR)
        out = cv2.convertScaleAbs(out, alpha=1.30, beta=18)
        return out
    except Exception:
        return frame


def build_body_mask(roi):
    roi2 = enhance_dark(roi)
    gray = cv2.cvtColor(roi2, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(roi2, cv2.COLOR_BGR2HSV)

    # 暗色身体：黑衣服、黑裤子、头发
    dark = cv2.inRange(gray, 0, DARK_GRAY_THRESHOLD)

    # 边缘：身体边界、鞋、手臂边缘
    edges = cv2.Canny(gray, EDGE_LOW, EDGE_HIGH)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8), iterations=1)

    # 去除灯带强光
    bright = cv2.inRange(hsv[:, :, 2], 210, 255)
    bright = cv2.dilate(bright, np.ones((17, 17), np.uint8), iterations=1)

    mask = cv2.bitwise_or(dark, edges)
    mask = cv2.bitwise_and(mask, cv2.bitwise_not(bright))

    # 横向强连接：把黑衣服、裤子、头发、鞋边连成横躺轮廓
    close_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (75, 17))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, close_kernel, iterations=2)

    dilate_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (19, 7))
    mask = cv2.dilate(mask, dilate_kernel, iterations=1)

    open_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, open_kernel, iterations=1)

    return mask


def detect_horizontal_fall(frame):
    h, w = frame.shape[:2]

    x1 = int(w * ROI_X1_RATIO)
    y1 = int(h * ROI_Y1_RATIO)
    x2 = int(w * ROI_X2_RATIO)
    y2 = int(h * ROI_Y2_RATIO)

    x1 = max(0, min(x1, w - 1))
    y1 = max(0, min(y1, h - 1))
    x2 = max(x1 + 20, min(x2, w))
    y2 = max(y1 + 20, min(y2, h))

    roi = frame[y1:y2, x1:x2].copy()
    rh, rw = roi.shape[:2]

    if rh < 30 or rw < 30:
        return None, (x1, y1, x2, y2), None

    mask = build_body_mask(roi)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    candidates = []

    for c in contours:
        area = cv2.contourArea(c)
        if area < MIN_AREA:
            continue

        x, y, bw, bh = cv2.boundingRect(c)
        if bh <= 0:
            continue

        aspect = bw / float(bh)
        width_ratio = bw / float(rw)
        height_ratio = bh / float(rh)

        if width_ratio < MIN_WIDTH_RATIO:
            continue
        if height_ratio < MIN_HEIGHT_RATIO or height_ratio > MAX_HEIGHT_RATIO:
            continue
        if aspect < MIN_ASPECT_RATIO:
            continue

        # 过滤太靠近 ROI 顶部的墙面/桌沿
        if y < rh * 0.03:
            continue

        score = area * aspect * width_ratio

        candidates.append({
            "x": int(x + x1),
            "y": int(y + y1),
            "w": int(bw),
            "h": int(bh),
            "area": round(float(area), 1),
            "aspect": round(float(aspect), 2),
            "width_ratio": round(float(width_ratio), 2),
            "height_ratio": round(float(height_ratio), 2),
            "score": round(float(score), 1),
            "method": "contour"
        })

    if candidates:
        candidates.sort(key=lambda z: z["score"], reverse=True)
        return candidates[0], (x1, y1, x2, y2), mask

    # 兜底：如果 contour 没连起来，直接用所有 mask 像素的外接框
    ys, xs = np.where(mask > 0)
    if len(xs) < MIN_MASK_PIXELS:
        return None, (x1, y1, x2, y2), mask

    bx1, bx2 = int(xs.min()), int(xs.max())
    by1, by2 = int(ys.min()), int(ys.max())

    bw = bx2 - bx1 + 1
    bh = by2 - by1 + 1

    if bh <= 0:
        return None, (x1, y1, x2, y2), mask

    aspect = bw / float(bh)
    width_ratio = bw / float(rw)
    height_ratio = bh / float(rh)

    if (
        width_ratio >= MIN_WIDTH_RATIO
        and MIN_HEIGHT_RATIO <= height_ratio <= MAX_HEIGHT_RATIO
        and aspect >= MIN_ASPECT_RATIO
    ):
        return {
            "x": int(bx1 + x1),
            "y": int(by1 + y1),
            "w": int(bw),
            "h": int(bh),
            "area": int(len(xs)),
            "aspect": round(float(aspect), 2),
            "width_ratio": round(float(width_ratio), 2),
            "height_ratio": round(float(height_ratio), 2),
            "score": round(float(len(xs) * aspect * width_ratio), 1),
            "method": "mask_bbox"
        }, (x1, y1, x2, y2), mask

    return None, (x1, y1, x2, y2), mask


def set_fall_state(state, box, stable):
    if not isinstance(state, dict):
        state = {}

    state["time"] = now_text()
    state["available"] = True
    state["stale"] = False
    state["visible"] = True
    state["person_visible"] = True

    state["best_class"] = "fall_fallback"
    state["class"] = "fall_fallback"
    state["best_confidence"] = 0.92
    state["conf"] = 0.92

    state["motion_state"] = "fall"
    state["still_duration"] = round(stable, 1)

    state["fall"] = True
    state["fall_suspected"] = True
    state["fall_candidate"] = True

    state["activity"] = "fall"
    state["vision_risk_level"] = 3
    state["risk"] = 3
    state["risk_hint"] = "最终裁判：检测到横向躺倒人体轮廓，判定疑似跌倒"
    state["fall_fallback_box"] = box
    state["referee"] = "horizontal_body_detector"

    return state


def set_non_fall_state(state, reason):
    if not isinstance(state, dict):
        state = {}

    cls = str(state.get("best_class", state.get("class", "no_person")))

    if "fall" in cls.lower():
        cls = "normal_person"

    state["time"] = now_text()
    state["fall"] = False
    state["fall_suspected"] = False
    state["fall_candidate"] = False

    state["best_class"] = cls
    state["class"] = cls

    if model_says_upright(state):
        state["visible"] = True
        state["person_visible"] = True
        state["activity"] = "normal_walk"
        state["motion_state"] = "moving"
        state["vision_risk_level"] = 1
        state["risk"] = 1
    else:
        state["activity"] = "no_person"
        state["vision_risk_level"] = 0
        state["risk"] = 0

    state["risk_hint"] = reason
    state["referee"] = "horizontal_body_detector_no_fall"

    return state


def draw_debug(frame, state, box=None, roi=None):
    out = frame.copy()

    if roi:
        x1, y1, x2, y2 = roi
        cv2.rectangle(out, (x1, y1), (x2, y2), (255, 255, 0), 2)

    if box:
        x = box["x"]
        y = box["y"]
        bw = box["w"]
        bh = box["h"]
        cv2.rectangle(out, (x, y), (x + bw, y + bh), (0, 0, 255), 3)
        cv2.putText(out, f"fall_fallback {box.get('method','')}",
                    (x, max(30, y - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)

    h, w = out.shape[:2]
    cv2.rectangle(out, (0, 0), (min(w, 920), 180), (0, 0, 0), -1)

    fall = bool(state.get("fall", False))
    risk = int(float(state.get("vision_risk_level", state.get("risk", 0)) or 0))
    color = (0, 0, 255) if fall or risk >= 3 else (255, 255, 255)

    lines = [
        f"visible: {state.get('visible', state.get('person_visible', False))}",
        f"class: {state.get('best_class', state.get('class', 'unknown'))}",
        f"motion: {state.get('motion_state', 'unknown')}",
        f"fall: {state.get('fall', False)}",
        f"activity: {state.get('activity', 'unknown')}",
        f"risk: {risk}",
        f"hint: {str(state.get('risk_hint', ''))[:60]}",
        "final_referee: HARD_HORIZONTAL_BODY"
    ]

    yy = 20
    for line in lines:
        cv2.putText(out, line, (10, yy), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, color, 2, cv2.LINE_AA)
        yy += 18

    return out


def main():
    print("最终视觉裁判启动：HARD_HORIZONTAL_BODY")
    print("读取原图：", RAW_IMAGE_FILE)
    print("输出终图：", FINAL_IMAGE_FILE)
    print("写入状态：", VISION_STATE_FILE)

    fall_start = None
    last_found = None
    last_print = 0

    while True:
        if not os.path.exists(RAW_IMAGE_FILE):
            time.sleep(LOOP_INTERVAL)
            continue

        frame = cv2.imread(RAW_IMAGE_FILE)
        if frame is None:
            time.sleep(LOOP_INTERVAL)
            continue

        state = read_json(VISION_STATE_FILE)
        now = time.time()

        # 正常站立/行走，直接否决
        if model_says_upright(state):
            fall_start = None
            last_found = None

            state = set_non_fall_state(state, "最终裁判：模型为站立/行走，非跌倒")
            write_json(VISION_STATE_FILE, state)

            debug = draw_debug(frame, state, None, None)
            cv2.imwrite(FINAL_IMAGE_FILE, debug, [cv2.IMWRITE_JPEG_QUALITY, 82])

            if now - last_print >= 1.0:
                print("[referee] upright -> fall=False")
                last_print = now

            time.sleep(LOOP_INTERVAL)
            continue

        box, roi, mask = detect_horizontal_fall(frame)

        if box:
            if fall_start is None:
                fall_start = now

            last_found = now
            stable = now - fall_start

            if stable >= FALL_STABLE_SECONDS:
                state = set_fall_state(state, box, stable)
                write_json(VISION_STATE_FILE, state)

                debug = draw_debug(frame, state, box, roi)
                cv2.imwrite(FINAL_IMAGE_FILE, debug, [cv2.IMWRITE_JPEG_QUALITY, 82])

                if now - last_print >= 0.8:
                    print("[referee] fall=True risk=3", box)
                    last_print = now
        else:
            if last_found is None or now - last_found > LOST_RESET_SECONDS:
                fall_start = None

            state = set_non_fall_state(state, "最终裁判：未检测到横向躺倒人体轮廓")
            write_json(VISION_STATE_FILE, state)

            debug = draw_debug(frame, state, None, roi)
            cv2.imwrite(FINAL_IMAGE_FILE, debug, [cv2.IMWRITE_JPEG_QUALITY, 82])

            if now - last_print >= 1.0:
                print("[referee] no horizontal body -> fall=False")
                last_print = now

        time.sleep(LOOP_INTERVAL)


if __name__ == "__main__":
    main()

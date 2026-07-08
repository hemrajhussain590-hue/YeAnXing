
# ============================================================
# 最终跌倒语音过滤器：必须放在所有 request_audio/play_audio 调用之前
# 规则：
# 只有 vision_state.json 明确 fall=True 或 risk>=3 时，才覆盖为 elder_wait_help.wav。
# 没有跌倒时，绝不播放 elder_wait_help.wav。
# ============================================================

import os as _final_audio_os
import json as _final_audio_json
import time as _final_audio_time

_FINAL_FALL_AUDIO_REPEAT_SECONDS = 6.0
_final_fall_elder_last_time = 0.0


def _final_read_visual_fall_active():
    path = os.path.join(PROJECT_DIR, "vision_state.json")

    try:
        with open(path, "r", encoding="utf-8") as f:
            v = _final_audio_json.load(f)
    except Exception:
        return False

    if not isinstance(v, dict):
        return False

    if v.get("stale") is True:
        return False

    try:
        risk = int(float(v.get("vision_risk_level", v.get("risk", 0)) or 0))
    except Exception:
        risk = 0

    cls = str(v.get("best_class", v.get("class", ""))).lower()
    hint = str(v.get("risk_hint", "")).lower()

    return (
        risk >= 3
        or bool(v.get("fall", False))
        or bool(v.get("fall_suspected", False))
        or bool(v.get("fall_candidate", False))
        or "fall_fallback" in cls
        or "跌倒" in hint
    )


def _final_fall_audio_filter(audio_file):
    global _final_fall_elder_last_time

    if not _final_read_visual_fall_active():
        return audio_file

    name = _final_audio_os.path.basename(str(audio_file))

    # 工作人员确认后可以对老人播确认语音
    if name == "elder_staff_ack.wav":
        return audio_file

    now = _final_audio_time.time()

    if now - _final_fall_elder_last_time >= _FINAL_FALL_AUDIO_REPEAT_SECONDS:
        _final_fall_elder_last_time = now
        try:
            _final_audio_os.system("pkill -f 'aplay|paplay|ffplay|mpg123' >/dev/null 2>&1")
        except Exception:
            pass
        print("[跌倒语音覆盖] 确认跌倒：只对老人播 elder_wait_help.wav")
        return os.path.join(PROJECT_DIR, "audio", "elder_wait_help.wav")

    print(f"[跌倒语音覆盖] 确认跌倒，屏蔽：{name}")
    return None


# 兼容旧补丁可能调用的名字
def _fall_elder_only_audio_filter(audio_file):
    return _final_fall_audio_filter(audio_file)


import csv
import json
import os
import subprocess
import time
from datetime import datetime


# ==============================
# 1. 项目路径配置
# 作用：统一管理语音、截图、日志、视觉状态、看板状态和工作人员确认文件
# ==============================

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

AUDIO_DIR = os.path.join(PROJECT_DIR, "audio")
SNAPSHOT_DIR = os.path.join(PROJECT_DIR, "snapshots")
REPORT_DIR = os.path.join(PROJECT_DIR, "reports")
VISION_DEBUG_DIR = os.path.join(PROJECT_DIR, "vision_debug")
LOG_DIR = os.path.join(PROJECT_DIR, "logs")

VISION_STATE_FILE = os.path.join(PROJECT_DIR, "vision_state.json")
DASHBOARD_STATE_FILE = os.path.join(PROJECT_DIR, "dashboard_state.json")
STAFF_ACK_FILE = os.path.join(PROJECT_DIR, "staff_ack.json")
SNAPSHOT_SCRIPT = os.path.join(PROJECT_DIR, "vision_snapshot_test.py")

EVENT_LOG_FILE = os.path.join(PROJECT_DIR, "event_log_v6.csv")
SNAPSHOT_LOG_FILE = os.path.join(LOG_DIR, "snapshot_v6.log")


# ==============================
# 2. 演示模式配置
# 作用：当前工位演示，不强制等到晚上 19:00；正式部署时改为 False
# ==============================

DEMO_FORCE_NIGHT = True
ENABLE_VISION_LEVEL2_ALERT = False
ENABLE_VISION_FALL_ALERT = True

# 调试加速：关闭关键事件后台截图。正式展示需要截图时改为 True。
ENABLE_EVENT_SNAPSHOT = False


# ==============================
# 3. 夜间布防时间配置
# 作用：正式逻辑为 19:00 到次日 07:00 才进入夜间监护
# ==============================

NIGHT_START_HOUR = 19
NIGHT_END_HOUR = 7
STARTUP_TO_ARM_DELAY = 5.0


# ==============================
# 4. GPIO 配置
# 作用：配置压力传感器、路径灯继电器、厕所门磁
# ==============================

PRESSURE_CHIP = "gpiochip4"
PRESSURE_LINE = "1"

RELAY_CHIP = "gpiochip4"
RELAY_LINE = "3"
LIGHT_ON_VALUE = "1"
LIGHT_OFF_VALUE = "0"

DOOR_ENABLE = True
DOOR_CHIP = "gpiochip4"
DOOR_LINE = "2"
DOOR_OPEN_VALUE = 1
DOOR_TYPE = "toilet"


# ==============================
# 5. 时间参数配置
# 作用：控制语音提醒、厕所门判断、厕所计时和回床确认
# ==============================

BED_EXIT_LIGHT_AUDIO_DELAY = 2.0
ELDER_SLOW_TIME = 8.0
RETURN_CONFIRM_TIME = 2.0

DOOR_CLOSE_WINDOW = 6.0
EXIT_DOOR_CLOSE_WINDOW = 3.5

VISION_EXIT_PROTECT_SECONDS = 5.0
MIN_TOILET_SECONDS = 3.0

TOILET_NORMAL_SECONDS = 12.0
TOILET_YELLOW_SECONDS = 20.0
TOILET_RED_SECONDS = 28.0

RETURN_VOICE_VISUAL_STABLE_SECONDS = 2.0

VISION_STALE_SECONDS = 5.0
LOOP_INTERVAL = 0.2

DOOR_SAMPLE_COUNT = 12
DOOR_SAMPLE_INTERVAL = 0.03
DOOR_OPEN_HOLD_SECONDS = 0.8

MIN_AUDIO_GAP = 4.0


# ==============================
# 6. 压力传感器防抖参数
# 作用：防止压力片瞬间抖动导致误布防或误开灯
# ==============================

PRESSURE_SAMPLE_COUNT = 8
PRESSURE_SAMPLE_INTERVAL = 0.03

ARM_BED_STABLE_SECONDS = 0.0
BED_EXIT_STABLE_SECONDS = 0.0


# ==============================
# 7. 语音文件配置
# 作用：以当前 audio 文件夹里的语音为准，缺失时自动跳过
# ==============================

AUDIO_STARTUP = os.path.join(AUDIO_DIR, "startup.wav")
AUDIO_NIGHT_ARMED = os.path.join(AUDIO_DIR, "night_armed.wav")

AUDIO_ELDER_LIGHT_ON = os.path.join(AUDIO_DIR, "elder_light_on.wav")
AUDIO_ELDER_SLOW = os.path.join(AUDIO_DIR, "elder_slow_down.wav")
AUDIO_ELDER_RETURN_SLOW = os.path.join(AUDIO_DIR, "elder_return_slow.wav")

AUDIO_STAFF_LEVEL2 = os.path.join(AUDIO_DIR, "staff_level2.wav")
AUDIO_STAFF_LEVEL3 = os.path.join(AUDIO_DIR, "staff_level3.wav")
AUDIO_STAFF_FALL_ALARM = os.path.join(AUDIO_DIR, "staff_fall_alarm.wav")

AUDIO_ELDER_WAIT_HELP = os.path.join(AUDIO_DIR, "elder_wait_help.wav")
AUDIO_ELDER_STAFF_ACK = os.path.join(AUDIO_DIR, "elder_staff_ack.wav")


# ==============================
# 8. 截图事件配置
# 作用：关键节点调用视觉截图程序，后台执行，不阻塞主流程
# ==============================

SNAPSHOT_EVENT_MAP = {
    "检测到离床": "BED_EXIT",
    "门磁第一次打开": "DOOR_FIRST_OPEN",
    "进入厕所": "ENTER_TOILET",
    "离开厕所": "LEAVE_TOILET",
    "返回床边": "RETURNING",
    "厕所黄色警报": "TOILET_YELLOW",
    "厕所红色警报": "TOILET_RED",
    "视觉跌倒报警": "FALL_ALARM",
    "稳定回床": "RETURN_CONFIRMED"
}


# ==============================
# 9. 全局状态变量
# 作用：保持继电器进程、门磁保持时间和语音队列
# ==============================

RELAY_PROCESS = None
LIGHT_STATE = False
LAST_DOOR_OPEN_TIME = None
LAST_AUDIO_TIME = 0.0
PENDING_AUDIO = None


# ==============================
# 10. 基础工具函数
# 作用：时间、命令执行、JSON 读写
# ==============================

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_time(text):
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None


def is_night_time():
    if DEMO_FORCE_NIGHT:
        return True

    hour = datetime.now().hour

    if NIGHT_START_HOUR > NIGHT_END_HOUR:
        return hour >= NIGHT_START_HOUR or hour < NIGHT_END_HOUR

    return NIGHT_START_HOUR <= hour < NIGHT_END_HOUR


def run_cmd(cmd, timeout=5):
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout
    )


def load_json(path):
    if not os.path.exists(path):
        return {}

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def atomic_write_json(path, data):
    tmp_path = path + ".tmp"

    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    os.replace(tmp_path, path)


# ==============================
# 11. 语音播放
# 作用：非阻塞语音请求，避免语音卡住门磁检测和状态判断
# ==============================

def play_audio_now(path):
    global LAST_AUDIO_TIME

    if not os.path.exists(path):
        print(f"[语音跳过] 文件不存在：{path}")
        return False

    subprocess.Popen(
        ["aplay", path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    LAST_AUDIO_TIME = time.time()
    print(f"[语音播放] {os.path.basename(path)}")
    return True



# ==============================
# 跌倒语音模式：只对老人播报
# 规则：
# 视觉跌倒后，不播放 staff_fall_alarm.wav / staff_level3.wav / staff_level2.wav。
# 只播放 elder_wait_help.wav。
# 工作人员确认后，可播放 elder_staff_ack.wav。
# ==============================

import os as _audio_os
import json as _audio_json
import time as _audio_time

_FALL_ELDER_ONLY_REPEAT_SECONDS = 8.0
_fall_elder_last_audio_time = 0.0

def _read_visual_fall_active_for_audio():
    path = globals().get("VISION_STATE_FILE", os.path.join(PROJECT_DIR, "vision_state.json"))
    try:
        with open(path, "r", encoding="utf-8") as f:
            v = _audio_json.load(f)
    except Exception:
        return False

    try:
        risk = int(float(v.get("vision_risk_level", v.get("risk", 0)) or 0))
    except Exception:
        risk = 0

    cls = str(v.get("best_class", v.get("class", ""))).lower()
    hint = str(v.get("risk_hint", "")).lower()

    return (
        risk >= 3
        or bool(v.get("fall_suspected", False))
        or bool(v.get("fall_candidate", False))
        or bool(v.get("fall", False))
        or "fall" in cls
        or "跌倒" in hint
    )

def _get_elder_wait_help_audio():
    return os.path.join(PROJECT_DIR, "audio", "elder_wait_help.wav")

def _get_elder_staff_ack_audio():
    return os.path.join(PROJECT_DIR, "audio", "elder_staff_ack.wav")

def _stop_audio_for_fall():
    try:
        _audio_os.system("pkill -f 'aplay|paplay|ffplay|mpg123' >/dev/null 2>&1")
    except Exception:
        pass

def _fall_elder_only_audio_filter(audio_file):
    global _fall_elder_last_audio_time

    if not _read_visual_fall_active_for_audio():
        return audio_file

    name = _audio_os.path.basename(str(audio_file))

    # 工作人员确认老人提示可以播
    if name == "elder_staff_ack.wav":
        return audio_file

    # 跌倒期间，所有工作人员报警音、二级音、普通行动音都不播
    now = _audio_time.time()

    if now - _fall_elder_last_audio_time >= _FALL_ELDER_ONLY_REPEAT_SECONDS:
        _fall_elder_last_audio_time = now
        _stop_audio_for_fall()
        print("[跌倒语音] 只对老人播报：elder_wait_help.wav")
        return _get_elder_wait_help_audio()

    print(f"[跌倒语音] 已屏蔽：{name}")
    return None


def request_audio(path, force=False):
    try:
        _checked_audio = _final_fall_audio_filter(path)
        if not _checked_audio:
            return False
        path = _checked_audio
    except Exception as _audio_e:
        print("[跌倒语音覆盖] 检查失败：", _audio_e)
    try:
        _checked_audio = _fall_elder_only_audio_filter(path)
        if not _checked_audio:
            return False
        path = _checked_audio
    except Exception as _e:
        print("[跌倒语音] 过滤失败：", _e)
    global PENDING_AUDIO

    if not os.path.exists(path):
        print(f"[语音跳过] 文件不存在：{path}")
        return False

    if force:
        PENDING_AUDIO = None
        return play_audio_now(path)

    now = time.time()

    if now - LAST_AUDIO_TIME >= MIN_AUDIO_GAP:
        return play_audio_now(path)

    earliest_time = LAST_AUDIO_TIME + MIN_AUDIO_GAP
    PENDING_AUDIO = {
        "path": path,
        "earliest_time": earliest_time
    }

    print(f"[语音排队] {os.path.basename(path)}")
    return True


def process_pending_audio():
    global PENDING_AUDIO

    if not PENDING_AUDIO:
        return

    if time.time() >= PENDING_AUDIO["earliest_time"]:
        path = PENDING_AUDIO["path"]
        PENDING_AUDIO = None
        play_audio_now(path)


def play_fall_alarm_audio():
    request_audio(AUDIO_STAFF_FALL_ALARM, force=True)
    time.sleep(1.2)
    request_audio(AUDIO_ELDER_WAIT_HELP, force=True)


# ==============================
# 12. 压力传感器读取
# 作用：判断老人卧床或离床，并加入采样防抖
# ==============================

def read_pressure_raw():
    result = run_cmd(["gpioget", PRESSURE_CHIP, PRESSURE_LINE], timeout=3)
    value = result.stdout.strip()

    if value not in ("0", "1"):
        raise RuntimeError(
            f"压力传感器读取异常：stdout={result.stdout.strip()} stderr={result.stderr.strip()}"
        )

    return int(value)


def get_bed_state():
    raw = read_pressure_raw()

    if raw == 1:
        return "卧床", raw

    return "离床", raw


# ==============================
# 13. 门磁读取
# 作用：读取厕所门开关状态并做防抖
# ==============================

def read_door_once():
    commands = [
        ["gpioget", "--bias=pull-up", DOOR_CHIP, DOOR_LINE],
        ["gpioget", "-B", "pull-up", DOOR_CHIP, DOOR_LINE],
        ["gpioget", DOOR_CHIP, DOOR_LINE]
    ]

    last_error = ""

    for cmd in commands:
        try:
            result = run_cmd(cmd, timeout=2)
            value = result.stdout.strip()

            if value in ("0", "1"):
                return int(value)

            last_error = result.stderr.strip()
        except Exception as e:
            last_error = str(e)

    raise RuntimeError(f"门磁单次读取异常：{last_error}")


def read_door_debounced():
    global LAST_DOOR_OPEN_TIME

    if not DOOR_ENABLE:
        return 0, []

    values = []

    for _ in range(DOOR_SAMPLE_COUNT):
        try:
            value = read_door_once()
            if value in (0, 1):
                values.append(value)
        except Exception:
            pass

        time.sleep(DOOR_SAMPLE_INTERVAL)

    if not values:
        raise RuntimeError("门磁连续采样失败")

    current_time = time.time()
    ones = values.count(1)

    if ones >= 1:
        LAST_DOOR_OPEN_TIME = current_time
        return 1, values

    if LAST_DOOR_OPEN_TIME is not None:
        if current_time - LAST_DOOR_OPEN_TIME <= DOOR_OPEN_HOLD_SECONDS:
            return 1, values

    return 0, values


def read_door_state():
    if not DOOR_ENABLE:
        return {
            "door_enabled": False,
            "door_available": False,
            "door_open": False,
            "door_state": "未启用",
            "door_raw": "",
            "door_samples": [],
            "door_hint": "门磁未启用"
        }

    try:
        raw, samples = read_door_debounced()
    except Exception as e:
        return {
            "door_enabled": True,
            "door_available": False,
            "door_open": False,
            "door_state": "读取失败",
            "door_raw": "",
            "door_samples": [],
            "door_hint": f"门磁读取失败：{e}"
        }

    door_open = raw == DOOR_OPEN_VALUE

    return {
        "door_enabled": True,
        "door_available": True,
        "door_type": DOOR_TYPE,
        "door_open": door_open,
        "door_state": "打开" if door_open else "关闭",
        "door_raw": raw,
        "door_samples": samples,
        "door_hint": f"厕所门{'打开' if door_open else '关闭'}"
    }


def summarize_door(door_state):
    if not door_state.get("door_enabled", False):
        return "门磁未启用"

    if not door_state.get("door_available", False):
        return door_state.get("door_hint", "门磁不可用")

    return (
        f"{door_state.get('door_hint')}，"
        f"raw={door_state.get('door_raw')}，"
        f"samples={door_state.get('door_samples')}"
    )


# ==============================
# 14. 路径灯控制
# 作用：离床后打开路径灯，回床确认后关闭
# ==============================

def release_relay_process():
    global RELAY_PROCESS

    if RELAY_PROCESS is not None and RELAY_PROCESS.poll() is None:
        RELAY_PROCESS.terminate()

        try:
            RELAY_PROCESS.wait(timeout=1)
        except subprocess.TimeoutExpired:
            RELAY_PROCESS.kill()

    RELAY_PROCESS = None


def cleanup_old_relay_holders():
    pattern = f"gpioset.*{RELAY_CHIP}.*{RELAY_LINE}"
    subprocess.run(
        ["pkill", "-f", pattern],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


def set_light(on):
    global RELAY_PROCESS
    global LIGHT_STATE

    value = LIGHT_ON_VALUE if on else LIGHT_OFF_VALUE

    if LIGHT_STATE == on and RELAY_PROCESS is not None and RELAY_PROCESS.poll() is None:
        return True

    release_relay_process()

    RELAY_PROCESS = subprocess.Popen(
        ["gpioset", "--mode=signal", RELAY_CHIP, f"{RELAY_LINE}={value}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    time.sleep(0.1)

    if RELAY_PROCESS.poll() is not None:
        stdout, stderr = RELAY_PROCESS.communicate()
        print(f"[路径灯失败] stdout={stdout.strip()} stderr={stderr.strip()}")
        RELAY_PROCESS = None
        return False

    LIGHT_STATE = on
    print("[路径灯] 开启" if on else "[路径灯] 关闭")
    return True


def force_light_off():
    global LIGHT_STATE

    release_relay_process()

    result = run_cmd(
        ["gpioset", RELAY_CHIP, f"{RELAY_LINE}={LIGHT_OFF_VALUE}"],
        timeout=3
    )

    if result.returncode != 0:
        print(f"[路径灯强制关闭失败] {result.stderr.strip()}")
    else:
        print("[路径灯] 已强制关闭")

    LIGHT_STATE = False


# ==============================
# 15. 视觉状态读取
# 作用：读取 vision_behavior_test.py 输出的 vision_state.json
# ==============================

def default_vision_state(hint="视觉状态暂不可用"):
    return {
        "time": "",
        "available": False,
        "stale": True,
        "person_visible": False,
        "best_class": "",
        "best_confidence": 0.0,
        "motion_state": "unknown",
        "still_duration": 0.0,
        "fall_candidate": False,
        "fall_suspected": False,
        "vision_risk_level": 0,
        "risk_hint": hint
    }


def read_vision_state():
    state = load_json(VISION_STATE_FILE)

    if not state:
        return default_vision_state("视觉状态文件不存在，请确认 vision_behavior_test.py 是否运行")

    state["available"] = True
    state["stale"] = False

    state_time = parse_time(state.get("time", ""))

    if state_time is None:
        state["available"] = False
        state["stale"] = True
        state["risk_hint"] = "视觉状态时间异常"
        return state

    age = (datetime.now() - state_time).total_seconds()
    state["age_seconds"] = round(age, 1)

    if age > VISION_STALE_SECONDS:
        state["available"] = False
        state["stale"] = True
        state["risk_hint"] = f"视觉状态超过 {VISION_STALE_SECONDS} 秒未更新"

    return state


def vision_has_person(vision_state):
    return bool(vision_state.get("available", False) and vision_state.get("person_visible", False))


def vision_fall_detected(vision_state):
    if not ENABLE_VISION_FALL_ALERT:
        return False

    if not vision_state or not vision_state.get("available", False):
        return False

    fall_suspected = bool(vision_state.get("fall_suspected", False))

    try:
        risk = int(vision_state.get("vision_risk_level", 0))
    except Exception:
        risk = 0

    return fall_suspected or risk >= 3


def vision_level2_detected(vision_state):
    if not ENABLE_VISION_LEVEL2_ALERT:
        return False

    if not vision_state or not vision_state.get("available", False):
        return False

    try:
        risk = int(vision_state.get("vision_risk_level", 0))
    except Exception:
        risk = 0

    return risk >= 2


def summarize_vision(vision_state):
    if not vision_state or not vision_state.get("available", False):
        return "视觉暂不可用"

    return (
        f"视觉：看到人={vision_state.get('person_visible')}，"
        f"类别={vision_state.get('best_class')}，"
        f"运动={vision_state.get('motion_state')}，"
        f"跌倒={vision_state.get('fall_suspected')}，"
        f"风险={vision_state.get('vision_risk_level')}级，"
        f"{vision_state.get('risk_hint')}"
    )


# ==============================
# 16. 截图功能
# 作用：关键事件后台调用截图脚本，不阻塞语音和主流程
# ==============================

def take_snapshot_async(event_name):
    if not ENABLE_EVENT_SNAPSHOT:
        return ""

    snapshot_label = SNAPSHOT_EVENT_MAP.get(event_name, "")

    if not snapshot_label:
        return ""

    if not os.path.exists(SNAPSHOT_SCRIPT):
        print("[截图跳过] vision_snapshot_test.py 不存在")
        return ""

    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)

    cmd = (
        f"cd {PROJECT_DIR} && "
        f"source /opt/tros/humble/setup.bash && "
        f"python3 {SNAPSHOT_SCRIPT} {snapshot_label} >> {SNAPSHOT_LOG_FILE} 2>&1"
    )

    subprocess.Popen(
        ["bash", "-lc", cmd],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    print(f"[截图后台] {snapshot_label}")
    return snapshot_label


# ==============================
# 17. 工作人员确认
# 作用：黄色警报、红色警报、跌倒报警后读取看板确认状态
# ==============================

def reset_staff_ack():
    atomic_write_json(STAFF_ACK_FILE, {
        "ack_required": False,
        "acknowledged": False,
        "ack_type": "",
        "ack_time": "",
        "message": ""
    })


def request_staff_ack(ack_type, message):
    atomic_write_json(STAFF_ACK_FILE, {
        "ack_required": True,
        "acknowledged": False,
        "ack_type": ack_type,
        "ack_time": "",
        "message": message
    })


def read_staff_ack():
    return load_json(STAFF_ACK_FILE)


def staff_acknowledged(expected_type=None):
    data = read_staff_ack()

    if not bool(data.get("ack_required", False) and data.get("acknowledged", False)):
        return False

    if expected_type is None:
        return True

    return data.get("ack_type", "") == expected_type


# ==============================
# 18. 日志与看板
# 作用：写 CSV 日志，更新 dashboard_state.json
# ==============================

def init_log():
    os.makedirs(LOG_DIR, exist_ok=True)

    if os.path.exists(EVENT_LOG_FILE):
        return

    with open(EVENT_LOG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "time",
            "state",
            "event",
            "bed_state",
            "off_bed_seconds",
            "toilet_seconds",
            "risk_level",
            "alarm_color",
            "alarm_level_text",
            "action",
            "snapshot_label",
            "vision_hint",
            "door_hint"
        ])


def write_log(
    state,
    event,
    bed_state,
    off_bed_seconds,
    toilet_seconds,
    risk_level,
    alarm_color,
    alarm_level_text,
    action,
    snapshot_label,
    vision_state,
    door_state
):
    init_log()

    with open(EVENT_LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            now_text(),
            state,
            event,
            bed_state,
            round(off_bed_seconds, 1),
            round(toilet_seconds, 1) if toilet_seconds is not None else "",
            risk_level,
            alarm_color,
            alarm_level_text,
            action,
            snapshot_label,
            vision_state.get("risk_hint", ""),
            door_state.get("door_hint", "")
        ])


def update_dashboard(
    system_state,
    event,
    bed_state,
    off_bed_seconds,
    toilet_seconds,
    risk_level,
    alarm_color,
    alarm_level_text,
    light_on,
    action,
    vision_state,
    door_state,
    snapshot_label="",
    ack_required=False,
    staff_ack=False,
    ack_type=""
):
    old_state = load_json(DASHBOARD_STATE_FILE)

    state = {
        "time": now_text(),

        "system_state": system_state,
        "last_event": event,
        "last_action": action,

        "bed_state": bed_state,
        "off_bed_seconds": round(off_bed_seconds, 1),
        "toilet_seconds": round(toilet_seconds, 1) if toilet_seconds is not None else 0,

        "risk_level": risk_level,
        "alarm_color": alarm_color,
        "alarm_level_text": alarm_level_text,
        "warning_level": alarm_level_text,
        "status_color": alarm_color,

        "light_state": "开启" if light_on else "关闭",

        "last_snapshot": old_state.get("last_snapshot", ""),
        "last_snapshot_event": snapshot_label or old_state.get("last_snapshot_event", ""),
        "latest_report": old_state.get("latest_report", ""),

        "vision_available": vision_state.get("available", False),
        "vision_stale": vision_state.get("stale", True),
        "vision_person_visible": vision_state.get("person_visible", False),
        "vision_best_class": vision_state.get("best_class", ""),
        "vision_best_confidence": vision_state.get("best_confidence", 0.0),
        "vision_motion_state": vision_state.get("motion_state", "unknown"),
        "vision_still_duration": vision_state.get("still_duration", 0.0),
        "vision_fall_candidate": vision_state.get("fall_candidate", False),
        "vision_fall_suspected": vision_state.get("fall_suspected", False),
        "vision_risk_level": vision_state.get("vision_risk_level", 0),
        "vision_hint": vision_state.get("risk_hint", ""),

        "door_enabled": door_state.get("door_enabled", False),
        "door_available": door_state.get("door_available", False),
        "door_type": door_state.get("door_type", ""),
        "door_open": door_state.get("door_open", False),
        "door_state": door_state.get("door_state", ""),
        "door_raw": door_state.get("door_raw", ""),
        "door_samples": door_state.get("door_samples", []),
        "door_hint": door_state.get("door_hint", ""),

        "ack_required": ack_required,
        "staff_acknowledged": staff_ack,
        "ack_type": ack_type
    }

    atomic_write_json(DASHBOARD_STATE_FILE, state)


def record_event(
    system_state,
    event,
    bed_state,
    off_bed_seconds,
    toilet_seconds,
    risk_level,
    alarm_color,
    alarm_level_text,
    action,
    light_on,
    vision_state,
    door_state,
    ack_required=False,
    staff_ack=False,
    ack_type="",
    snapshot=True
):
    snapshot_label = ""

    if snapshot:
        snapshot_label = take_snapshot_async(event)

    write_log(
        state=system_state,
        event=event,
        bed_state=bed_state,
        off_bed_seconds=off_bed_seconds,
        toilet_seconds=toilet_seconds,
        risk_level=risk_level,
        alarm_color=alarm_color,
        alarm_level_text=alarm_level_text,
        action=action,
        snapshot_label=snapshot_label,
        vision_state=vision_state,
        door_state=door_state
    )

    update_dashboard(
        system_state=system_state,
        event=event,
        bed_state=bed_state,
        off_bed_seconds=off_bed_seconds,
        toilet_seconds=toilet_seconds,
        risk_level=risk_level,
        alarm_color=alarm_color,
        alarm_level_text=alarm_level_text,
        light_on=light_on,
        action=action,
        vision_state=vision_state,
        door_state=door_state,
        snapshot_label=snapshot_label,
        ack_required=ack_required,
        staff_ack=staff_ack,
        ack_type=ack_type
    )

    print(f"[{now_text()}] {event}：{action}")


# ==============================
# 19. 厕所超时检查
# 作用：厕所计时用于判断老人是否长时间不出来，可能在厕所内摔倒或行动困难
# ==============================

def check_toilet_timeout(
    system_state,
    bed_state,
    off_bed_seconds,
    toilet_seconds,
    light_on,
    vision_state,
    door_state,
    toilet_yellow_done,
    toilet_red_done
):
    if toilet_seconds is None:
        return toilet_yellow_done, toilet_red_done

    if toilet_seconds >= TOILET_YELLOW_SECONDS and not toilet_yellow_done:
        toilet_yellow_done = True
        request_audio(AUDIO_STAFF_LEVEL2)
        request_staff_ack("yellow", "老人如厕时间偏长，请工作人员确认已关注。")

        record_event(
            system_state=system_state,
            event="厕所黄色警报",
            bed_state=bed_state,
            off_bed_seconds=off_bed_seconds,
            toilet_seconds=toilet_seconds,
            risk_level=2,
            alarm_color="yellow",
            alarm_level_text="黄色警报",
            action="老人如厕时间超过黄色阈值，可能存在行动困难或身体不适，提醒工作人员关注",
            light_on=light_on,
            vision_state=vision_state,
            door_state=door_state,
            ack_required=True,
            staff_ack=False,
            ack_type="yellow",
            snapshot=True
        )

    if toilet_seconds >= TOILET_RED_SECONDS and not toilet_red_done:
        toilet_red_done = True
        request_audio(AUDIO_STAFF_LEVEL3)
        request_staff_ack("red", "老人如厕时间严重超时，请工作人员立即处理。")

        record_event(
            system_state=system_state,
            event="厕所红色警报",
            bed_state=bed_state,
            off_bed_seconds=off_bed_seconds,
            toilet_seconds=toilet_seconds,
            risk_level=3,
            alarm_color="red",
            alarm_level_text="红色警报",
            action="老人如厕时间严重超出正常范围，可能在厕所内摔倒、晕倒或无法返回，要求工作人员立即查看",
            light_on=light_on,
            vision_state=vision_state,
            door_state=door_state,
            ack_required=True,
            staff_ack=False,
            ack_type="red",
            snapshot=True
        )

    return toilet_yellow_done, toilet_red_done


# ==============================
# 20. 进入返回状态
# 作用：只记录离开厕所，不立即播放返回语音；返回语音由 RETURNING 状态根据视觉确认后延迟播放
# ==============================

def enter_returning(
    bed_state,
    off_bed_seconds,
    toilet_seconds,
    reason,
    light_on,
    vision_state,
    door_state
):
    record_event(
        system_state="RETURNING",
        event="离开厕所",
        bed_state=bed_state,
        off_bed_seconds=off_bed_seconds,
        toilet_seconds=toilet_seconds,
        risk_level=1,
        alarm_color="green",
        alarm_level_text="正常返回",
        action=reason,
        light_on=light_on,
        vision_state=vision_state,
        door_state=door_state,
        snapshot=True
    )

    return "RETURNING"


# ==============================
# 21. 主程序状态机
# 作用：完整场景逻辑；当前演示第一个正常场景
# ==============================

def main():
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)
    os.makedirs(VISION_DEBUG_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)

    init_log()
    reset_staff_ack()
    cleanup_old_relay_holders()
    force_light_off()

    system_state = "STARTUP"

    program_start_time = time.time()
    earliest_arm_time = program_start_time + STARTUP_TO_ARM_DELAY

    off_bed_start_time = None
    return_candidate_time = None

    first_door_open_time = None
    toilet_start_time = None
    toilet_end_time = None
    toilet_mode = ""
    second_door_open_time = None
    vision_exit_allowed_time = None

    return_voice_seen_start = None
    return_voice_done = False

    bed_exit_light_audio_done = False
    elder_slow_done = False

    toilet_yellow_done = False
    toilet_red_done = False

    fall_alarm_done = False
    staff_ack_audio_done = False

    bed_stable_start_time = None
    exit_stable_start_time = None

    last_bed_state = None
    last_door_open = None

    print("======================================")
    print("夜安行 V6 主程序启动：压力防抖完整修正版")
    print("======================================")
    print(f"DEMO_FORCE_NIGHT={DEMO_FORCE_NIGHT}")
    print(f"床压：{PRESSURE_CHIP} line {PRESSURE_LINE}")
    print(f"路径灯：{RELAY_CHIP} line {RELAY_LINE}")
    print(f"门磁：{DOOR_CHIP} line {DOOR_LINE}")
    print(f"厕所时间：正常 {TOILET_NORMAL_SECONDS}s，黄色 {TOILET_YELLOW_SECONDS}s，红色 {TOILET_RED_SECONDS}s")
    print("布防逻辑：压力传感器检测到卧床后布防")
    print("离床逻辑：布防后压力传感器检测到离床即开灯")
    print(f"视觉状态：{VISION_STATE_FILE}")
    print(f"事件日志：{EVENT_LOG_FILE}")
    print("按 Ctrl + C 退出")
    print("======================================")

    request_audio(AUDIO_STARTUP, force=True)

    try:
        while True:
            process_pending_audio()
            current_time = time.time()

            bed_state, pressure_raw = get_bed_state()
            door_state = read_door_state()
            vision_state = read_vision_state()

            door_open = bool(door_state.get("door_open", False))
            door_rising_edge = last_door_open is not None and (not last_door_open) and door_open
            door_falling_edge = last_door_open is not None and last_door_open and (not door_open)

            if bed_state != last_bed_state:
                print(f"[{now_text()}] 床压={bed_state} raw={pressure_raw}")
                last_bed_state = bed_state

            if last_door_open is None or door_open != last_door_open:
                print(f"[{now_text()}] {summarize_door(door_state)}")
                last_door_open = door_open

            if system_state not in ("STARTUP", "WAIT_NIGHT", "WAIT_BED", "ARMED_BED"):
                if vision_fall_detected(vision_state):
                    system_state = "FALL_ALARM"

            if system_state == "STARTUP":
                if is_night_time():
                    system_state = "WAIT_BED"

                    record_event(
                        system_state=system_state,
                        event="等待卧床",
                        bed_state=bed_state,
                        off_bed_seconds=0,
                        toilet_seconds=None,
                        risk_level=0,
                        alarm_color="green",
                        alarm_level_text="正常",
                        action="当前处于夜间监护时段，等待压力传感器检测到老人卧床",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        snapshot=False
                    )
                else:
                    system_state = "WAIT_NIGHT"

            elif system_state == "WAIT_NIGHT":
                update_dashboard(
                    system_state=system_state,
                    event="非夜间待机",
                    bed_state=bed_state,
                    off_bed_seconds=0,
                    toilet_seconds=None,
                    risk_level=0,
                    alarm_color="green",
                    alarm_level_text="待机",
                    light_on=LIGHT_STATE,
                    action="当前不在 19:00 到次日 07:00 的夜间监护时段，系统保持待机",
                    vision_state=vision_state,
                    door_state=door_state
                )

                if is_night_time():
                    system_state = "WAIT_BED"

            elif system_state == "WAIT_BED":
                if bed_state == "卧床":
                    if bed_stable_start_time is None:
                        bed_stable_start_time = current_time
                    bed_stable_seconds = current_time - bed_stable_start_time
                else:
                    bed_stable_start_time = None
                    bed_stable_seconds = 0

                update_dashboard(
                    system_state=system_state,
                    event="等待老人卧床",
                    bed_state=bed_state,
                    off_bed_seconds=0,
                    toilet_seconds=None,
                    risk_level=0,
                    alarm_color="green",
                    alarm_level_text="等待布防",
                    light_on=LIGHT_STATE,
                    action=f"等待压力传感器连续稳定卧床 {ARM_BED_STABLE_SECONDS} 秒；当前稳定卧床 {round(bed_stable_seconds, 1)} 秒",
                    vision_state=vision_state,
                    door_state=door_state
                )

                if (
                    bed_state == "卧床"
                    and bed_stable_seconds >= ARM_BED_STABLE_SECONDS
                    and current_time >= earliest_arm_time
                ):
                    system_state = "ARMED_BED"
                    exit_stable_start_time = None

                    request_audio(AUDIO_NIGHT_ARMED)

                    record_event(
                        system_state=system_state,
                        event="夜间布防",
                        bed_state=bed_state,
                        off_bed_seconds=0,
                        toilet_seconds=None,
                        risk_level=0,
                        alarm_color="green",
                        alarm_level_text="已布防",
                        action="压力传感器首次检测到老人卧床，夜间监护正式布防",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        snapshot=False
                    )

            elif system_state == "ARMED_BED":
                if bed_state == "离床":
                    if exit_stable_start_time is None:
                        exit_stable_start_time = current_time
                    exit_stable_seconds = current_time - exit_stable_start_time
                else:
                    exit_stable_start_time = None
                    exit_stable_seconds = 0

                update_dashboard(
                    system_state=system_state,
                    event="夜间已布防",
                    bed_state=bed_state,
                    off_bed_seconds=0,
                    toilet_seconds=None,
                    risk_level=0,
                    alarm_color="green",
                    alarm_level_text="正常",
                    light_on=LIGHT_STATE,
                    action=f"老人卧床，系统处于夜间守护状态；连续离床 {round(exit_stable_seconds, 1)} 秒后才会触发路径灯",
                    vision_state=vision_state,
                    door_state=door_state
                )

                if bed_state == "离床" and exit_stable_seconds >= BED_EXIT_STABLE_SECONDS:
                    system_state = "TO_TOILET"

                    off_bed_start_time = current_time
                    return_candidate_time = None

                    first_door_open_time = None
                    toilet_start_time = None
                    toilet_end_time = None
                    toilet_mode = ""
                    second_door_open_time = None
                    vision_exit_allowed_time = None

                    return_voice_seen_start = None
                    return_voice_done = False

                    bed_exit_light_audio_done = False
                    elder_slow_done = False

                    toilet_yellow_done = False
                    toilet_red_done = False

                    fall_alarm_done = False
                    staff_ack_audio_done = False
                    reset_staff_ack()

                    set_light(True)

                    record_event(
                        system_state=system_state,
                        event="检测到离床",
                        bed_state=bed_state,
                        off_bed_seconds=0,
                        toilet_seconds=None,
                        risk_level=0,
                        alarm_color="green",
                        alarm_level_text="正常离床",
                        action="压力传感器检测到老人起身离床，路径灯立即开启，进入去厕所路上监测",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        snapshot=True
                    )

            elif system_state == "TO_TOILET":
                off_bed_seconds = current_time - off_bed_start_time

                if off_bed_seconds >= BED_EXIT_LIGHT_AUDIO_DELAY and not bed_exit_light_audio_done:
                    bed_exit_light_audio_done = True
                    request_audio(AUDIO_ELDER_LIGHT_ON)

                if off_bed_seconds >= ELDER_SLOW_TIME and not elder_slow_done:
                    elder_slow_done = True
                    request_audio(AUDIO_ELDER_SLOW)

                    record_event(
                        system_state=system_state,
                        event="老人慢行提醒",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=None,
                        risk_level=1,
                        alarm_color="green",
                        alarm_level_text="正常提醒",
                        action="老人离床达到 8 秒，播放慢行提醒，路径灯保持开启",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        snapshot=False
                    )

                if door_rising_edge:
                    system_state = "DOOR_DECIDE"
                    first_door_open_time = current_time

                    record_event(
                        system_state=system_state,
                        event="门磁第一次打开",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=None,
                        risk_level=1,
                        alarm_color="green",
                        alarm_level_text="厕所门打开",
                        action="检测到厕所门第一次打开，进入 6 秒门状态判断窗口",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        snapshot=True
                    )

                update_dashboard(
                    system_state=system_state,
                    event="去厕所路上",
                    bed_state=bed_state,
                    off_bed_seconds=off_bed_seconds,
                    toilet_seconds=None,
                    risk_level=1,
                    alarm_color="green",
                    alarm_level_text="正常行走",
                    light_on=LIGHT_STATE,
                    action=f"路径灯保持开启，等待厕所门打开；{summarize_vision(vision_state)}",
                    vision_state=vision_state,
                    door_state=door_state
                )

            elif system_state == "DOOR_DECIDE":
                off_bed_seconds = current_time - off_bed_start_time
                wait_seconds = current_time - first_door_open_time

                if door_falling_edge:
                    system_state = "IN_TOILET"
                    toilet_mode = "closed_door"
                    toilet_start_time = current_time
                    toilet_end_time = None

                    record_event(
                        system_state=system_state,
                        event="进入厕所",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=0,
                        risk_level=1,
                        alarm_color="green",
                        alarm_level_text="正常如厕",
                        action="6 秒内检测到第一次关门，判断为关门型如厕；厕所计时从第一次关门时刻开始",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        snapshot=True
                    )

                elif wait_seconds >= DOOR_CLOSE_WINDOW:
                    system_state = "IN_TOILET"
                    toilet_mode = "open_door"
                    toilet_start_time = first_door_open_time
                    toilet_end_time = None
                    vision_exit_allowed_time = current_time + VISION_EXIT_PROTECT_SECONDS

                    record_event(
                        system_state=system_state,
                        event="进入厕所",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=0,
                        risk_level=1,
                        alarm_color="green",
                        alarm_level_text="正常如厕",
                        action="6 秒内未检测到第一次关门，判断为未关门型如厕；厕所计时从第一次开门时刻开始",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        snapshot=True
                    )

                else:
                    update_dashboard(
                        system_state=system_state,
                        event="厕所门判断中",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=None,
                        risk_level=1,
                        alarm_color="green",
                        alarm_level_text="门状态判断",
                        light_on=LIGHT_STATE,
                        action=f"厕所门已打开，正在判断老人是否关门，剩余约 {round(DOOR_CLOSE_WINDOW - wait_seconds, 1)} 秒",
                        vision_state=vision_state,
                        door_state=door_state
                    )

            elif system_state == "IN_TOILET":
                off_bed_seconds = current_time - off_bed_start_time
                toilet_seconds = current_time - toilet_start_time

                toilet_yellow_done, toilet_red_done = check_toilet_timeout(
                    system_state=system_state,
                    bed_state=bed_state,
                    off_bed_seconds=off_bed_seconds,
                    toilet_seconds=toilet_seconds,
                    light_on=LIGHT_STATE,
                    vision_state=vision_state,
                    door_state=door_state,
                    toilet_yellow_done=toilet_yellow_done,
                    toilet_red_done=toilet_red_done
                )

                if toilet_mode in ("closed_door", "late_closed_door"):
                    if door_rising_edge and toilet_seconds >= MIN_TOILET_SECONDS:
                        system_state = "EXIT_DOOR_DECIDE"
                        second_door_open_time = current_time

                        record_event(
                            system_state=system_state,
                            event="第二次开门",
                            bed_state=bed_state,
                            off_bed_seconds=off_bed_seconds,
                            toilet_seconds=toilet_seconds,
                            risk_level=1,
                            alarm_color="green",
                            alarm_level_text="离开确认",
                            action="关门型如厕流程中检测到第二次开门，进入 3.5 秒离开厕所确认窗口；此时不播放返回语音",
                            light_on=LIGHT_STATE,
                            vision_state=vision_state,
                            door_state=door_state,
                            snapshot=False
                        )

                elif toilet_mode == "open_door":
                    if door_falling_edge:
                        toilet_mode = "late_closed_door"

                        record_event(
                            system_state=system_state,
                            event="迟到关门",
                            bed_state=bed_state,
                            off_bed_seconds=off_bed_seconds,
                            toilet_seconds=toilet_seconds,
                            risk_level=1,
                            alarm_color="green",
                            alarm_level_text="迟到关门",
                            action="第一次开门后超过判断窗口才检测到关门，判断为迟到关门型如厕；厕所计时继续运行，后续按关门型流程处理",
                            light_on=LIGHT_STATE,
                            vision_state=vision_state,
                            door_state=door_state,
                            snapshot=False
                        )

                    elif current_time >= vision_exit_allowed_time:
                        if vision_has_person(vision_state) and toilet_seconds >= MIN_TOILET_SECONDS:
                            toilet_end_time = current_time
                            toilet_seconds = toilet_end_time - toilet_start_time

                            system_state = enter_returning(
                                bed_state=bed_state,
                                off_bed_seconds=off_bed_seconds,
                                toilet_seconds=toilet_seconds,
                                reason="未关门型如厕流程中，摄像头重新识别到老人出现在返回路径；厕所计时截止，进入返回床边监测",
                                light_on=LIGHT_STATE,
                                vision_state=vision_state,
                                door_state=door_state
                            )

                            return_voice_seen_start = None
                            return_voice_done = False

                if system_state == "IN_TOILET":
                    if toilet_red_done:
                        risk_level = 3
                        alarm_color = "red"
                        alarm_text = "红色警报"
                    elif toilet_yellow_done:
                        risk_level = 2
                        alarm_color = "yellow"
                        alarm_text = "黄色警报"
                    else:
                        risk_level = 1
                        alarm_color = "green"
                        alarm_text = "厕所计时正常"

                    ack_data = read_staff_ack()
                    update_dashboard(
                        system_state=system_state,
                        event="厕所内监测",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=toilet_seconds,
                        risk_level=risk_level,
                        alarm_color=alarm_color,
                        alarm_level_text=alarm_text,
                        light_on=LIGHT_STATE,
                        action=f"老人处于厕所内，模式={toilet_mode}；厕所计时用于判断老人是否长时间不出来或可能在厕所内发生异常",
                        vision_state=vision_state,
                        door_state=door_state,
                        ack_required=ack_data.get("ack_required", False),
                        staff_ack=ack_data.get("acknowledged", False),
                        ack_type=ack_data.get("ack_type", "")
                    )

            elif system_state == "EXIT_DOOR_DECIDE":
                off_bed_seconds = current_time - off_bed_start_time
                toilet_seconds = current_time - toilet_start_time
                wait_seconds = current_time - second_door_open_time

                toilet_yellow_done, toilet_red_done = check_toilet_timeout(
                    system_state=system_state,
                    bed_state=bed_state,
                    off_bed_seconds=off_bed_seconds,
                    toilet_seconds=toilet_seconds,
                    light_on=LIGHT_STATE,
                    vision_state=vision_state,
                    door_state=door_state,
                    toilet_yellow_done=toilet_yellow_done,
                    toilet_red_done=toilet_red_done
                )

                if door_falling_edge:
                    toilet_end_time = current_time
                    toilet_seconds = toilet_end_time - toilet_start_time

                    system_state = enter_returning(
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=toilet_seconds,
                        reason="关门型如厕流程中检测到第二次关门；厕所计时以第二次关门截止，进入返回床边监测；返回语音等待视觉确认老人后再播放",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state
                    )

                    return_voice_seen_start = None
                    return_voice_done = False

                elif wait_seconds >= EXIT_DOOR_CLOSE_WINDOW:
                    if vision_has_person(vision_state):
                        toilet_end_time = current_time
                        toilet_seconds = toilet_end_time - toilet_start_time

                        system_state = enter_returning(
                            bed_state=bed_state,
                            off_bed_seconds=off_bed_seconds,
                            toilet_seconds=toilet_seconds,
                            reason="第二次开门后未检测到关门，但视觉识别到老人出现在返回路径；厕所计时截止，进入返回床边监测",
                            light_on=LIGHT_STATE,
                            vision_state=vision_state,
                            door_state=door_state
                        )

                        return_voice_seen_start = None
                        return_voice_done = False
                    else:
                        update_dashboard(
                            system_state=system_state,
                            event="离开厕所确认中",
                            bed_state=bed_state,
                            off_bed_seconds=off_bed_seconds,
                            toilet_seconds=toilet_seconds,
                            risk_level=1,
                            alarm_color="green",
                            alarm_level_text="离开确认",
                            light_on=LIGHT_STATE,
                            action="已检测到第二次开门，等待第二次关门或视觉确认老人出现在返回路径",
                            vision_state=vision_state,
                            door_state=door_state
                        )
                else:
                    update_dashboard(
                        system_state=system_state,
                        event="离开厕所确认中",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=toilet_seconds,
                        risk_level=1,
                        alarm_color="green",
                        alarm_level_text="离开确认",
                        light_on=LIGHT_STATE,
                        action=f"已检测到第二次开门，等待第二次关门，剩余约 {round(EXIT_DOOR_CLOSE_WINDOW - wait_seconds, 1)} 秒",
                        vision_state=vision_state,
                        door_state=door_state
                    )

            elif system_state == "RETURNING":
                off_bed_seconds = current_time - off_bed_start_time
                toilet_seconds = toilet_end_time - toilet_start_time if toilet_end_time and toilet_start_time else None

                if not return_voice_done:
                    if vision_has_person(vision_state):
                        if return_voice_seen_start is None:
                            return_voice_seen_start = current_time
                            print(f"[{now_text()}] 返回语音等待：视觉已检测到老人，开始 2 秒稳定确认")

                        stable_seen = current_time - return_voice_seen_start

                        if stable_seen >= RETURN_VOICE_VISUAL_STABLE_SECONDS:
                            return_voice_done = True
                            request_audio(AUDIO_ELDER_RETURN_SLOW)

                            record_event(
                                system_state=system_state,
                                event="返回床边",
                                bed_state=bed_state,
                                off_bed_seconds=off_bed_seconds,
                                toilet_seconds=toilet_seconds,
                                risk_level=1,
                                alarm_color="green",
                                alarm_level_text="正常返回",
                                action="视觉稳定检测到老人已离开厕所并出现在返回路径，延迟 2 秒后播放返回床边提醒",
                                light_on=LIGHT_STATE,
                                vision_state=vision_state,
                                door_state=door_state,
                                snapshot=False
                            )
                    else:
                        return_voice_seen_start = None

                if bed_state == "卧床":
                    if return_candidate_time is None:
                        return_candidate_time = current_time

                        record_event(
                            system_state=system_state,
                            event="疑似回床",
                            bed_state=bed_state,
                            off_bed_seconds=off_bed_seconds,
                            toilet_seconds=toilet_seconds,
                            risk_level=1,
                            alarm_color="green",
                            alarm_level_text="回床确认中",
                            action="压力传感器恢复卧床，开始连续 2 秒回床确认",
                            light_on=LIGHT_STATE,
                            vision_state=vision_state,
                            door_state=door_state,
                            snapshot=False
                        )

                    stable_seconds = current_time - return_candidate_time

                    if stable_seconds >= RETURN_CONFIRM_TIME:
                        set_light(False)

                        record_event(
                            system_state="ARMED_BED",
                            event="稳定回床",
                            bed_state=bed_state,
                            off_bed_seconds=off_bed_seconds,
                            toilet_seconds=toilet_seconds,
                            risk_level=0,
                            alarm_color="green",
                            alarm_level_text="活动结束",
                            action="连续卧床达到 2 秒，确认老人回床，路径灯关闭，本次夜间活动记录完成",
                            light_on=LIGHT_STATE,
                            vision_state=vision_state,
                            door_state=door_state,
                            snapshot=True
                        )

                        system_state = "ARMED_BED"

                        off_bed_start_time = None
                        return_candidate_time = None
                        first_door_open_time = None
                        toilet_start_time = None
                        toilet_end_time = None
                        toilet_mode = ""
                        second_door_open_time = None
                        vision_exit_allowed_time = None
                        return_voice_seen_start = None
                        return_voice_done = False
                        exit_stable_start_time = None
                        reset_staff_ack()

                else:
                    return_candidate_time = None

                    update_dashboard(
                        system_state=system_state,
                        event="返回床边",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=toilet_seconds,
                        risk_level=1,
                        alarm_color="green",
                        alarm_level_text="正常返回",
                        light_on=LIGHT_STATE,
                        action=f"老人从厕所返回床边途中，路径灯保持开启；返回语音状态={'已播放' if return_voice_done else '等待视觉确认'}；{summarize_vision(vision_state)}",
                        vision_state=vision_state,
                        door_state=door_state
                    )

            elif system_state == "FALL_ALARM":
                off_bed_seconds = current_time - off_bed_start_time if off_bed_start_time else 0
                toilet_seconds = current_time - toilet_start_time if toilet_start_time else None

                if not fall_alarm_done:
                    fall_alarm_done = True
                    request_staff_ack("fall", "检测到老人疑似跌倒，请工作人员确认收到信息。")
                    play_fall_alarm_audio()

                    record_event(
                        system_state=system_state,
                        event="视觉跌倒报警",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=toilet_seconds,
                        risk_level=3,
                        alarm_color="red",
                        alarm_level_text="红色跌倒报警",
                        action="视觉检测到疑似跌倒，立即进入红色报警，通知工作人员并安抚老人",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        ack_required=True,
                        staff_ack=False,
                        ack_type="fall",
                        snapshot=True
                    )

                ack = staff_acknowledged("fall")

                if ack and not staff_ack_audio_done:
                    staff_ack_audio_done = True
                    request_audio(AUDIO_ELDER_STAFF_ACK, force=True)

                    record_event(
                        system_state=system_state,
                        event="工作人员确认收到",
                        bed_state=bed_state,
                        off_bed_seconds=off_bed_seconds,
                        toilet_seconds=toilet_seconds,
                        risk_level=3,
                        alarm_color="red",
                        alarm_level_text="救援确认",
                        action="工作人员已在看板确认收到信息，系统向老人播放救援确认语音",
                        light_on=LIGHT_STATE,
                        vision_state=vision_state,
                        door_state=door_state,
                        ack_required=True,
                        staff_ack=True,
                        ack_type="fall",
                        snapshot=False
                    )

                update_dashboard(
                    system_state=system_state,
                    event="红色跌倒报警",
                    bed_state=bed_state,
                    off_bed_seconds=off_bed_seconds,
                    toilet_seconds=toilet_seconds,
                    risk_level=3,
                    alarm_color="red",
                    alarm_level_text="红色跌倒报警",
                    light_on=LIGHT_STATE,
                    action="检测到老人疑似跌倒，等待工作人员处理",
                    vision_state=vision_state,
                    door_state=door_state,
                    ack_required=True,
                    staff_ack=ack,
                    ack_type="fall"
                )

            time.sleep(LOOP_INTERVAL)

    except KeyboardInterrupt:
        print()
        print("正在退出夜安行 V6 主程序，关闭路径灯")
        force_light_off()

        update_dashboard(
            system_state="STOPPED",
            event="程序停止",
            bed_state="未知",
            off_bed_seconds=0,
            toilet_seconds=None,
            risk_level=0,
            alarm_color="green",
            alarm_level_text="停止",
            light_on=False,
            action="主程序停止，路径灯关闭",
            vision_state=default_vision_state("主程序已停止"),
            door_state={
                "door_enabled": DOOR_ENABLE,
                "door_available": False,
                "door_open": False,
                "door_state": "未知",
                "door_raw": "",
                "door_samples": [],
                "door_hint": "主程序已停止"
            }
        )

        print("夜安行 V6 主程序已退出")


if __name__ == "__main__":
    main()
# ============================================================
# 跌倒语音最终覆盖规则
# 规则：
# 1. 视觉跌倒后，不对工作人员播放 staff_fall_alarm / staff_level3 / staff_level2。
# 2. 跌倒后所有普通语音统一覆盖为 elder_wait_help.wav。
# 3. elder_wait_help.wav 内容应为：“不要慌张，已联系工作人员。”
# 4. 工作人员确认后允许播放 elder_staff_ack.wav。
# ============================================================

import os as _final_audio_os
import json as _final_audio_json
import time as _final_audio_time

_FINAL_FALL_AUDIO_REPEAT_SECONDS = 6.0
_final_fall_elder_last_time = 0.0


def _final_read_visual_fall_active():
    path = globals().get("VISION_STATE_FILE", os.path.join(PROJECT_DIR, "vision_state.json"))

    try:
        with open(path, "r", encoding="utf-8") as f:
            v = _final_audio_json.load(f)
    except Exception:
        return False

    if not isinstance(v, dict):
        return False

    try:
        risk = int(float(v.get("vision_risk_level", v.get("risk", 0)) or 0))
    except Exception:
        risk = 0

    cls = str(v.get("best_class", v.get("class", ""))).lower()
    hint = str(v.get("risk_hint", "")).lower()

    return (
        risk >= 3
        or bool(v.get("fall", False))
        or bool(v.get("fall_suspected", False))
        or bool(v.get("fall_candidate", False))
        or "fall" in cls
        or "跌倒" in hint
    )


def _final_elder_wait_help_path():
    return os.path.join(PROJECT_DIR, "audio", "elder_wait_help.wav")


def _final_elder_staff_ack_path():
    return os.path.join(PROJECT_DIR, "audio", "elder_staff_ack.wav")


def _final_stop_current_audio():
    try:
        _final_audio_os.system("pkill -f 'aplay|paplay|ffplay|mpg123' >/dev/null 2>&1")
    except Exception:
        pass


def _final_fall_audio_filter(audio_file):
    global _final_fall_elder_last_time

    if not _final_read_visual_fall_active():
        return audio_file

    name = _final_audio_os.path.basename(str(audio_file))

    # 工作人员确认后，对老人播“工作人员已确认”
    if name == "elder_staff_ack.wav":
        return audio_file

    # 跌倒期间，不允许任何工作人员报警音和普通行动音继续播
    now = _final_audio_time.time()

    if now - _final_fall_elder_last_time >= _FINAL_FALL_AUDIO_REPEAT_SECONDS:
        _final_fall_elder_last_time = now
        _final_stop_current_audio()
        print("[跌倒语音覆盖] 跌倒后只对老人播报：elder_wait_help.wav")
        return _final_elder_wait_help_path()

    print(f"[跌倒语音覆盖] 已屏蔽：{name}")
    return None

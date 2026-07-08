import json
import os
from datetime import datetime
from flask import Flask, redirect, request, send_file, send_from_directory, jsonify


# ==============================
# 1. 路径配置
# ==============================

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

DASHBOARD_STATE_FILE = os.path.join(PROJECT_DIR, "dashboard_state.json")
STAFF_ACK_FILE = os.path.join(PROJECT_DIR, "staff_ack.json")
EVENT_LOG_FILE = os.path.join(PROJECT_DIR, "event_log_v6.csv")

SNAPSHOT_DIR = os.path.join(PROJECT_DIR, "snapshots")
REPORT_DIR = os.path.join(PROJECT_DIR, "reports")
VISION_DEBUG_DIR = os.path.join(PROJECT_DIR, "vision_debug")
VISION_LATEST_IMAGE = os.path.join(VISION_DEBUG_DIR, "vision_behavior_latest.jpg")
VISION_FINAL_REFEREE_IMAGE = os.path.join(VISION_DEBUG_DIR, "vision_fall_referee_latest.jpg")

VISION_DEBUG_LATEST = os.path.join(VISION_DEBUG_DIR, "vision_behavior_latest.jpg")

app = Flask(__name__)


# ==============================
# 2. 工具函数
# ==============================

def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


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


def safe(value, default=""):
    if value is None:
        return default
    return value


def get_latest_file(directory, suffixes):
    if not os.path.isdir(directory):
        return ""

    files = []

    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue

        if not any(name.lower().endswith(s) for s in suffixes):
            continue

        files.append((os.path.getmtime(path), name))

    if not files:
        return ""

    files.sort(reverse=True)
    return files[0][1]


def get_state():
    state = load_json(DASHBOARD_STATE_FILE)

    if not state:
        state = {
            "time": now_text(),
            "system_state": "NO_DATA",
            "last_event": "等待数据",
            "last_action": "dashboard_state.json 暂无数据，请确认主程序是否运行",
            "bed_state": "未知",
            "off_bed_seconds": 0,
            "toilet_seconds": 0,
            "risk_level": 0,
            "alarm_color": "gray",
            "alarm_level_text": "无数据",
            "light_state": "未知",
            "vision_available": False,
            "vision_person_visible": False,
            "vision_best_class": "",
            "vision_best_confidence": 0.0,
            "vision_motion_state": "",
            "vision_fall_suspected": False,
            "vision_risk_level": 0,
            "vision_hint": "",
            "door_state": "未知",
            "door_hint": "",
            "door_raw": "",
            "ack_required": False,
            "staff_acknowledged": False,
            "ack_type": ""
        }

    return state


def get_ack():
    return load_json(STAFF_ACK_FILE)


# ==============================
# 3. 样式配置
# ==============================

def color_style(alarm_color):
    if alarm_color == "red":
        return {
            "bg": "#2b0606",
            "main": "#dc2626",
            "soft": "#fee2e2",
            "card": "#fff5f5",
            "text": "#111827"
        }

    if alarm_color == "yellow":
        return {
            "bg": "#332100",
            "main": "#d97706",
            "soft": "#fef3c7",
            "card": "#fffbeb",
            "text": "#111827"
        }

    if alarm_color == "gray":
        return {
            "bg": "#111827",
            "main": "#6b7280",
            "soft": "#e5e7eb",
            "card": "#f9fafb",
            "text": "#111827"
        }

    return {
        "bg": "#052e1b",
        "main": "#16a34a",
        "soft": "#dcfce7",
        "card": "#f0fdf4",
        "text": "#111827"
    }


def ack_button_html(state, ack):
    ack_required = bool(state.get("ack_required", False))
    staff_acknowledged = bool(state.get("staff_acknowledged", False))
    ack_type = state.get("ack_type", "") or ack.get("ack_type", "")
    alarm_color = state.get("alarm_color", "green")

    if not ack_required and alarm_color in ("green", "gray"):
        return "<div class='ack normal'>当前无报警确认任务</div>"

    if staff_acknowledged or ack.get("acknowledged", False):
        ack_time = ack.get("ack_time", "")
        return f"<div class='ack ok'>工作人员已确认<br>{ack_time}</div>"

    if ack_type == "yellow" or alarm_color == "yellow":
        title = "黄色警报确认"
        desc = "如厕时间偏长，请确认已关注。"
        text = "确认已关注"
        cls = "btn-yellow"
        post_type = "yellow"

    elif ack_type == "fall":
        title = "跌倒报警确认"
        desc = "疑似跌倒，请确认收到救援信息。"
        text = "确认收到救援信息"
        cls = "btn-red"
        post_type = "fall"

    else:
        title = "红色警报确认"
        desc = "严重异常，请确认收到并处理。"
        text = "确认收到并处理"
        cls = "btn-red"
        post_type = "red"

    return f"""
    <div class="ack warn">
        <b>{title}</b>
        <span>{desc}</span>
        <form method="post" action="/ack">
            <input type="hidden" name="ack_type" value="{post_type}">
            <button class="{cls}" type="submit">{text}</button>
        </form>
    </div>
    """


# ==============================
# 4. 首页：一页式看板
# ==============================

@app.route("/", methods=["GET"])
def index():
    state = get_state()
    ack = get_ack()

    alarm_color = state.get("alarm_color", "green")
    style = color_style(alarm_color)

    risk_level = state.get("risk_level", 0)
    alarm_text = state.get("alarm_level_text", "正常")

    ack_html = ack_button_html(state, ack)

    latest_snapshot = get_latest_file(SNAPSHOT_DIR, [".jpg", ".jpeg", ".png"])

    if os.path.exists(VISION_DEBUG_LATEST):
        vision_html = "<img class='live-img' src='/vision_debug/latest.jpg'>"
    else:
        vision_html = "<div class='img-empty'>暂无视觉调试图</div>"

    if latest_snapshot:
        snapshot_html = f"<div class='img-empty'>最近截图：{latest_snapshot}<br><br><a href='/snapshots/{latest_snapshot}' target='_blank'>打开 / 下载截图</a></div>"
    else:
        snapshot_html = "<div class='img-empty'>暂无事件截图</div>"

    html = f"""
    <!doctype html>
    <html lang="zh-CN">
    <head>
        <meta charset="utf-8">
        <meta http-equiv="refresh" content="1">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>夜安行安全看板</title>
        <style>
            * {{
                box-sizing: border-box;
            }}

            html, body {{
                margin: 0;
                width: 100%;
                height: 100%;
                overflow: hidden;
                font-family: Arial, "Microsoft YaHei", sans-serif;
                background: {style["bg"]};
                color: #111827;
            }}

            .page {{
                width: 100vw;
                height: 100vh;
                padding: 10px;
                display: grid;
                grid-template-rows: 58px 1fr 34px;
                gap: 8px;
            }}

            .top {{
                background: {style["card"]};
                border-radius: 14px;
                padding: 8px 14px;
                display: grid;
                grid-template-columns: 250px 1fr 360px;
                align-items: center;
                gap: 10px;
            }}

            .title {{
                font-size: 24px;
                font-weight: 900;
                color: {style["main"]};
                white-space: nowrap;
            }}

            .pills {{
                display: flex;
                gap: 8px;
                flex-wrap: nowrap;
                overflow: hidden;
            }}

            .pill {{
                padding: 7px 11px;
                border-radius: 999px;
                background: {style["soft"]};
                color: {style["main"]};
                font-weight: 800;
                font-size: 14px;
                white-space: nowrap;
            }}

            .time {{
                font-size: 14px;
                font-weight: 800;
                text-align: right;
                color: #374151;
            }}

            .main {{
                min-height: 0;
                display: grid;
                grid-template-columns: 330px 1fr 390px;
                gap: 8px;
            }}

            .col {{
                min-height: 0;
                display: grid;
                gap: 8px;
            }}

            .left {{
                grid-template-rows: 1fr 1fr 1fr;
            }}

            .center {{
                grid-template-rows: 190px 1fr;
            }}

            .right {{
                grid-template-rows: 1fr 210px;
            }}

            .card {{
                min-height: 0;
                background: white;
                border-radius: 14px;
                padding: 12px;
                box-shadow: 0 4px 18px rgba(0,0,0,0.18);
                overflow: hidden;
            }}

            .card-title {{
                font-size: 17px;
                font-weight: 900;
                color: {style["main"]};
                margin-bottom: 8px;
            }}

            .item {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 8px;
                padding: 5px 0;
                border-bottom: 1px solid #e5e7eb;
                font-size: 14px;
            }}

            .item span:first-child {{
                color: #6b7280;
                white-space: nowrap;
            }}

            .item span:last-child {{
                font-weight: 900;
                text-align: right;
                word-break: break-all;
            }}

            .action {{
                height: 100%;
                background: {style["soft"]};
                border-left: 8px solid {style["main"]};
                border-radius: 12px;
                padding: 12px;
                font-size: 18px;
                line-height: 1.5;
                font-weight: 900;
                overflow: hidden;
            }}

            .ack {{
                margin-top: 8px;
                padding: 10px;
                border-radius: 12px;
                font-weight: 800;
                font-size: 14px;
            }}

            .ack.normal {{
                background: #f3f4f6;
                color: #374151;
            }}

            .ack.ok {{
                background: #dcfce7;
                color: #166534;
            }}

            .ack.warn {{
                background: #fff7ed;
                border: 2px solid {style["main"]};
                display: grid;
                grid-template-columns: 130px 1fr 180px;
                align-items: center;
                gap: 8px;
            }}

            .ack.warn span {{
                color: #374151;
            }}

            button {{
                border: none;
                color: white;
                font-size: 16px;
                font-weight: 900;
                border-radius: 10px;
                padding: 10px 14px;
                cursor: pointer;
                width: 100%;
            }}

            .btn-yellow {{
                background: #d97706;
            }}

            .btn-red {{
                background: #dc2626;
            }}

            .live-img,
            .snap-img {{
                width: 100%;
                height: calc(100% - 28px);
                object-fit: contain;
                background: #111827;
                border-radius: 10px;
            }}

            .img-empty {{
                height: calc(100% - 28px);
                background: #f3f4f6;
                color: #6b7280;
                display: flex;
                align-items: center;
                justify-content: center;
                border-radius: 10px;
                font-weight: 800;
            }}

            .bottom {{
                display: flex;
                gap: 8px;
                align-items: center;
                justify-content: space-between;
                color: white;
                font-size: 13px;
            }}

            .downloads {{
                display: flex;
                gap: 8px;
            }}

            .downloads a {{
                text-decoration: none;
                color: white;
                background: {style["main"]};
                padding: 7px 10px;
                border-radius: 8px;
                font-weight: 800;
                font-size: 13px;
            }}

            @media (max-width: 1200px) {{
                .top {{
                    grid-template-columns: 220px 1fr 260px;
                }}
                .main {{
                    grid-template-columns: 300px 1fr 330px;
                }}
                .item {{
                    font-size: 13px;
                }}
                .action {{
                    font-size: 16px;
                }}
            }}
        </style>
    </head>

    <body>
        <div class="page">
            <div class="top">
                <div class="title">夜安行安全看板</div>
                <div class="pills">
                    <div class="pill">系统：{safe(state.get("system_state"))}</div>
                    <div class="pill">风险：{risk_level}级</div>
                    <div class="pill">状态：{alarm_text}</div>
                    <div class="pill">事件：{safe(state.get("last_event"))}</div>
                </div>
                <div class="time">更新时间：{safe(state.get("time"))}</div>
            </div>

            <div class="main">
                <div class="col left">
                    <div class="card">
                        <div class="card-title">床压与路径灯</div>
                        <div class="item"><span>床压状态</span><span>{safe(state.get("bed_state"))}</span></div>
                        <div class="item"><span>离床时间</span><span>{safe(state.get("off_bed_seconds"), 0)} 秒</span></div>
                        <div class="item"><span>路径灯</span><span>{safe(state.get("light_state"))}</span></div>
                    </div>

                    <div class="card">
                        <div class="card-title">厕所门磁</div>
                        <div class="item"><span>门状态</span><span>{safe(state.get("door_state"))}</span></div>
                        <div class="item"><span>厕所计时</span><span>{safe(state.get("toilet_seconds"), 0)} 秒</span></div>
                        <div class="item"><span>原始值</span><span>{safe(state.get("door_raw"))}</span></div>
                    </div>

                    <div class="card">
                        <div class="card-title">视觉状态</div>
                        <div class="item"><span>视觉可用</span><span>{safe(state.get("vision_available"))}</span></div>
                        <div class="item"><span>看到老人</span><span>{safe(state.get("vision_person_visible"))}</span></div>
                        <div class="item"><span>类别</span><span>{safe(state.get("vision_best_class"))}</span></div>
                        <div class="item"><span>置信度</span><span>{safe(state.get("vision_best_confidence"), 0)}</span></div>
                        <div class="item"><span>视觉风险</span><span>{safe(state.get("vision_risk_level"), 0)} 级</span></div>
                    </div>
                </div>

                <div class="col center">
                    <div class="card">
                        <div class="card-title">当前处理动作</div>
                        <div class="action">{safe(state.get("last_action"))}</div>
                    </div>

                    <div class="card">
                        <div class="card-title">实时视觉调试图</div>
                        {vision_html}
                    </div>
                </div>

                <div class="col right">
                    <div class="card">
                        <div class="card-title">工作人员确认</div>
                        {ack_html}
                        <div class="item"><span>门磁提示</span><span>{safe(state.get("door_hint"))}</span></div>
                        <div class="item"><span>视觉提示</span><span>{safe(state.get("vision_hint"))}</span></div>
                    </div>

                    <div class="card">
                        <div class="card-title">最近事件截图</div>
                        {snapshot_html}
                    </div>
                </div>
            </div>

            <div class="bottom">
                <div>页面每 1 秒自动刷新。绿色正常，黄色关注，红色立即处理。</div>
                <div class="downloads">
                    <a href="/download/event_log">事件日志CSV</a>
                    <a href="/download/dashboard_state">状态JSON</a>
                    <a href="/download/staff_ack">确认JSON</a>
                    <a href="/api/state" target="_blank">API状态</a>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

    return html


# ==============================
# 5. 工作人员确认接口
# ==============================

@app.route("/ack", methods=["POST"])
def ack():
    ack_type = request.form.get("ack_type", "unknown")

    if ack_type == "yellow":
        message = "工作人员已确认黄色警报，正在关注老人状态。"
    elif ack_type == "red":
        message = "工作人员已确认红色警报，正在处理异常。"
    elif ack_type == "fall":
        message = "工作人员已确认跌倒报警，正在前往救援。"
    else:
        message = "工作人员已确认报警信息。"

    atomic_write_json(STAFF_ACK_FILE, {
        "ack_required": True,
        "acknowledged": True,
        "ack_type": ack_type,
        "ack_time": now_text(),
        "message": message
    })

    return redirect("/")


# ==============================
# 6. 下载与图片接口
# ==============================

@app.route("/download/event_log", methods=["GET"])
def download_event_log():
    if not os.path.exists(EVENT_LOG_FILE):
        return "事件日志不存在", 404
    return send_file(EVENT_LOG_FILE, as_attachment=True)


@app.route("/download/dashboard_state", methods=["GET"])
def download_dashboard_state():
    if not os.path.exists(DASHBOARD_STATE_FILE):
        return "看板状态文件不存在", 404
    return send_file(DASHBOARD_STATE_FILE, as_attachment=True)


@app.route("/download/staff_ack", methods=["GET"])
def download_staff_ack():
    if not os.path.exists(STAFF_ACK_FILE):
        return "确认状态文件不存在", 404
    return send_file(STAFF_ACK_FILE, as_attachment=True)


@app.route("/snapshots/<path:filename>", methods=["GET"])
def get_snapshot(filename):
    return send_from_directory(SNAPSHOT_DIR, filename, as_attachment=False)


@app.route("/reports/<path:filename>", methods=["GET"])
def get_report(filename):
    return send_from_directory(REPORT_DIR, filename, as_attachment=False)


@app.route("/vision_debug/latest.jpg", methods=["GET"])
def get_vision_latest():
    if not os.path.exists(VISION_DEBUG_LATEST):
        return "视觉调试图不存在", 404
    return send_file(VISION_DEBUG_LATEST, mimetype="image/jpeg")


@app.route("/api/state", methods=["GET"])
def api_state():
    return jsonify(get_state())


@app.route("/api/ack", methods=["GET"])
def api_ack():
    return jsonify(get_ack())


# ==============================
# 7. 主入口
# ==============================

if __name__ == "__main__":
    print("夜安行一页式看板启动")
    print("访问地址：http://RDK_IP:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)

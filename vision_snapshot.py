import os
import sys
import time
from datetime import datetime

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import CompressedImage


# ==============================
# 1. 参数配置区
# 作用：设置图像话题、截图目录和超时时间
# ==============================

IMAGE_TOPIC = "/image_combine_jpeg"
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT_DIR = os.path.join(PROJECT_DIR, "snapshots")
DEFAULT_EVENT_NAME = "vision_test"
SNAPSHOT_TIMEOUT = 20


# ==============================
# 2. 截图节点
# 作用：订阅双目图像话题，收到第一帧后保存为 jpg
# ==============================

class SnapshotNode(Node):
    def __init__(self, event_name):
        super().__init__("yeanxing_snapshot_node")

        self.event_name = event_name
        self.saved = False
        self.save_path = ""

        os.makedirs(SNAPSHOT_DIR, exist_ok=True)

        qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )

        self.sub = self.create_subscription(
            CompressedImage,
            IMAGE_TOPIC,
            self.image_callback,
            qos
        )

        self.get_logger().info(f"等待图像话题：{IMAGE_TOPIC}")

    def image_callback(self, msg):
        if self.saved:
            return

        if not msg.data:
            self.get_logger().warning("收到空图像，跳过")
            return

        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.event_name}_{now}.jpg"
        self.save_path = os.path.join(SNAPSHOT_DIR, filename)

        with open(self.save_path, "wb") as f:
            f.write(msg.data)

        self.saved = True
        self.get_logger().info(f"视觉截图已保存：{self.save_path}")


# ==============================
# 3. 事件名称读取
# 作用：运行时指定截图事件名称
# ==============================

def get_event_name():
    if len(sys.argv) >= 2:
        return sys.argv[1]
    return DEFAULT_EVENT_NAME


# ==============================
# 4. 主程序入口
# 作用：等待一帧图像并保存
# ==============================

def main():
    event_name = get_event_name()

    rclpy.init()
    node = SnapshotNode(event_name)

    start_time = time.time()

    while rclpy.ok() and not node.saved:
        rclpy.spin_once(node, timeout_sec=0.2)

        if time.time() - start_time > SNAPSHOT_TIMEOUT:
            node.get_logger().error(f"超过 {SNAPSHOT_TIMEOUT} 秒没有收到图像，截图失败")
            break

    saved = node.saved
    save_path = node.save_path

    node.destroy_node()
    rclpy.shutdown()

    if saved:
        print(save_path)
    else:
        print("SNAPSHOT_FAILED")


if __name__ == "__main__":
    main()
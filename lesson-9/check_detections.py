"""Lesson 9: wait for one detection message and one annotated picture, then exit 0 (or 1 on timeout).

Used by CI, and handy on your PC:  python3 check_detections.py
"""
import sys
import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray


class Checker(Node):
    def __init__(self):
        super().__init__('check_detections')
        self.dets = None
        self.annotated = False
        self.create_subscription(Detection2DArray, 'detections', self.on_dets, 10)
        self.create_subscription(Image, 'detections/image', self.on_img, 10)

    def on_dets(self, msg):
        if msg.detections and self.dets is None:
            self.dets = msg.detections[0]

    def on_img(self, msg):
        self.annotated = msg.width > 0 and len(msg.data) == msg.height * msg.step


def main():
    rclpy.init()
    node = Checker()
    deadline = time.time() + 40.0
    while time.time() < deadline and not (node.dets and node.annotated):
        rclpy.spin_once(node, timeout_sec=0.5)
    if node.dets and node.annotated:
        d = node.dets
        h = d.results[0].hypothesis
        print(f'OK: got "{h.class_id}" score {h.score:.2f} at ({d.bbox.center.position.x:.0f}, '
              f'{d.bbox.center.position.y:.0f}) size {d.bbox.size_x:.0f}x{d.bbox.size_y:.0f}, '
              'and an annotated picture')
        code = 0
    else:
        print('FAILED: no detections and/or no annotated picture within 40 s')
        code = 1
    node.destroy_node()
    rclpy.try_shutdown()
    sys.exit(code)


if __name__ == '__main__':
    main()

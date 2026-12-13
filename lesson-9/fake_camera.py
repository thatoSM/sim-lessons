"""Lesson 9: a pretend camera (no Gazebo). Publishes a picture on /camera/image_raw at 10 Hz.

Without arguments it publishes a moving coloured square. With `-p file:=photo.jpg` it publishes your photo,
which is the easiest way to test a real YOLO model: the model sees a real picture.
"""
import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image


class FakeCamera(Node):
    def __init__(self):
        super().__init__('fake_camera')
        self.declare_parameter('file', '')
        path = self.get_parameter('file').value
        self.photo = cv2.imread(path) if path else None
        if path and self.photo is None:
            raise RuntimeError(f'cannot read image {path}')
        self.pub = self.create_publisher(Image, 'camera/image_raw', 10)
        self.tick = 0
        self.create_timer(0.1, self.on_timer)

    def on_timer(self):
        if self.photo is not None:
            bgr = self.photo
        else:
            bgr = np.full((480, 640, 3), 90, np.uint8)
            x = 40 + (self.tick * 10) % 480
            cv2.rectangle(bgr, (x, 160), (x + 120, 320), (40, 80, 220), -1)
        self.tick += 1
        msg = Image()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'camera_link'
        msg.height, msg.width = bgr.shape[:2]
        msg.encoding = 'bgr8'
        msg.step = msg.width * 3
        msg.data = bgr.tobytes()
        self.pub.publish(msg)


def main():
    rclpy.init()
    node = FakeCamera()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

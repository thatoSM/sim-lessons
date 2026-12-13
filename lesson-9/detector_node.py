"""Lesson 9: a ROS 2 node that runs an ONNX detector on the camera topic.

In:   /camera/image_raw  (sensor_msgs/Image)
Out:  /detections        (vision_msgs/Detection2DArray)  one entry per object found
      /detections/image  (sensor_msgs/Image)             the picture with boxes drawn on it

To use YOUR model from road-scene-detector later, change only two parameters:
    --ros-args -p model:=/path/to/best.onnx -p names:=/path/to/road_scene.names
"""
import os
import time

import numpy as np
import rclpy
from detector import Detector, draw, load_names
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

HERE = os.path.dirname(os.path.abspath(__file__))


def image_to_bgr(msg):
    """sensor_msgs/Image -> numpy BGR. (cv_bridge would do this, but it is one more package to install.)"""
    channels = {'rgb8': 3, 'bgr8': 3, 'mono8': 1}.get(msg.encoding)
    if channels is None:
        raise ValueError(f'unsupported image encoding {msg.encoding!r}; use rgb8, bgr8 or mono8')
    rows = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.step)
    img = rows[:, :msg.width * channels].reshape(msg.height, msg.width, channels)
    if msg.encoding == 'rgb8':
        return np.ascontiguousarray(img[:, :, ::-1])
    if msg.encoding == 'mono8':
        return np.ascontiguousarray(np.repeat(img, 3, axis=2))
    return np.ascontiguousarray(img)


def bgr_to_image(img, header):
    msg = Image()
    msg.header = header
    msg.height, msg.width = img.shape[:2]
    msg.encoding = 'bgr8'
    msg.step = msg.width * 3
    msg.data = img.tobytes()
    return msg


class DetectorNode(Node):
    def __init__(self):
        super().__init__('detector')
        self.declare_parameter('model', os.path.join(HERE, 'models', 'dummy.onnx'))
        self.declare_parameter('names', os.path.join(HERE, 'road_scene.names'))
        self.declare_parameter('conf', 0.25)
        self.declare_parameter('use_gpu', False)
        self.declare_parameter('image_topic', '/camera/image_raw')
        self.declare_parameter('publish_annotated', True)

        model = self.get_parameter('model').value
        names = load_names(self.get_parameter('names').value)
        self.detector = Detector(model, names, conf=self.get_parameter('conf').value,
                                 use_gpu=self.get_parameter('use_gpu').value)
        self.get_logger().info(
            f'model {model} ({len(names)} class names), running on {self.detector.providers[0]}')
        self.annotate = self.get_parameter('publish_annotated').value
        self.det_pub = self.create_publisher(Detection2DArray, 'detections', 10)
        self.img_pub = self.create_publisher(Image, 'detections/image', 10)
        # depth 1: if we are slower than the camera, skip old frames instead of falling behind
        qos = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, depth=1)
        self.create_subscription(Image, self.get_parameter('image_topic').value, self.on_image, qos)
        self.frames, self.t0 = 0, time.time()

    def on_image(self, msg):
        try:
            bgr = image_to_bgr(msg)
        except ValueError as e:
            self.get_logger().error(str(e), throttle_duration_sec=5.0)
            return
        found = self.detector.detect(bgr)

        out = Detection2DArray()
        out.header = msg.header
        for d in found:
            det = Detection2D()
            det.header = msg.header
            det.bbox.center.position.x = (d.x1 + d.x2) / 2.0
            det.bbox.center.position.y = (d.y1 + d.y2) / 2.0
            det.bbox.size_x = d.x2 - d.x1
            det.bbox.size_y = d.y2 - d.y1
            hyp = ObjectHypothesisWithPose()
            hyp.hypothesis.class_id = d.label  # a name, so other nodes do not need the names file
            hyp.hypothesis.score = d.score
            det.results.append(hyp)
            out.detections.append(det)
        self.det_pub.publish(out)
        if self.annotate:
            self.img_pub.publish(bgr_to_image(draw(bgr, found), msg.header))

        self.frames += 1
        if self.frames % 30 == 0:
            fps = 30 / (time.time() - self.t0)
            self.t0 = time.time()
            self.get_logger().info(f'{fps:.1f} frames/s, {len(found)} detections in the last frame')


def main():
    rclpy.init()
    node = DetectorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

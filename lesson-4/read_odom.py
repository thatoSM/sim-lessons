"""Lesson 4: print where the robot thinks it is, from the /odom topic."""
import math

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node


def yaw_from_quaternion(q):
    # Standard formula: a flat robot only turns around z, so we only need yaw
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class OdomReader(Node):
    def __init__(self):
        super().__init__('odom_reader')
        self.create_subscription(Odometry, 'odom', self.on_odom, 10)
        self.last_print = 0.0

    def on_odom(self, msg):
        now = self.get_clock().now().nanoseconds / 1e9
        if now - self.last_print < 1.0:  # odom arrives 50 times a second; print once a second
            return
        self.last_print = now
        p = msg.pose.pose.position
        yaw = yaw_from_quaternion(msg.pose.pose.orientation)
        self.get_logger().info(f'x={p.x:.2f} y={p.y:.2f} yaw={yaw:.2f}')


def main():
    rclpy.init()
    node = OdomReader()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

"""Lesson 11: a ROS 2 driver for a two-wheeled robot. /cmd_vel in, /odom (and the odom TF) out.

    python3 robot_driver.py                                   (mock hardware: a simulated robot, no wiring)
    python3 robot_driver.py --ros-args -p backend:=gpio --params-file params_pi.yaml     (on the Raspberry Pi)

The hardware sits behind hardware.py, so this node is identical in both cases. Safety:
  * velocity commands are clamped (max_linear, max_angular), and NaN becomes a stop
  * if no /cmd_vel arrives for cmd_timeout seconds, the wheels are stopped (watchdog)
  * the wheels are stopped when the node exits, even on an error
"""
import math
import os
import sys

import rclpy
import yaml
from diffdrive import CmdWatchdog, DiffDriveOdometry, safe_command, twist_to_wheels
from geometry_msgs.msg import Twist, TransformStamped
from hardware import GpioHardware, MockHardware
from nav_msgs.msg import Odometry
from rclpy.node import Node
from tf2_ros import TransformBroadcaster

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from physics import NOMINAL, sample_physics  # noqa: E402

RATE = 50.0  # Hz, the same as the Gazebo odometry in Lesson 4


class RobotDriver(Node):
    def __init__(self):
        super().__init__('robot_driver')
        self.declare_parameter('backend', 'mock')            # mock | gpio
        self.declare_parameter('mock_profile', 'nominal')    # nominal | mild | realistic | harsh (mock only)
        self.declare_parameter('wheel_radius', 0.0325)       # metres: a 65 mm TT-motor wheel
        self.declare_parameter('wheel_separation', 0.15)     # metres between the wheels
        self.declare_parameter('ticks_per_rev', 20)          # slots in the encoder disc
        self.declare_parameter('max_linear', 0.4)            # m/s (the Lesson 8 policy's top speed)
        self.declare_parameter('max_angular', 1.5)           # rad/s
        self.declare_parameter('max_wheel_speed', 0.45)      # m/s at full power, measure yours (Part 5 of the lesson)
        self.declare_parameter('cmd_timeout', 0.5)           # seconds
        self.declare_parameter('publish_tf', True)
        self.declare_parameter('pins_file', os.path.join(HERE, 'pins_pi.yaml'))

        get = lambda name: self.get_parameter(name).value  # noqa: E731
        self.max_linear, self.max_angular = get('max_linear'), get('max_angular')
        self.separation = get('wheel_separation')
        self.per_tick = 2.0 * math.pi * get('wheel_radius') / get('ticks_per_rev')
        self.hw = self._make_hardware(get)
        self.odom = DiffDriveOdometry(self.separation)
        self.watchdog = CmdWatchdog(get('cmd_timeout'))
        self.last_ticks = self.hw.read_ticks()
        self.target = (0.0, 0.0)
        self.stopped_by_watchdog = False
        self.v = self.w = 0.0

        self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
        self.odom_pub = self.create_publisher(Odometry, 'odom', 10)
        self.tf_pub = TransformBroadcaster(self) if get('publish_tf') else None
        self.create_timer(1.0 / RATE, self.on_timer)
        self.get_logger().info(f"robot_driver ready ({get('backend')} hardware), cmd_timeout {get('cmd_timeout')} s")

    def _make_hardware(self, get):
        radius, tpr = get('wheel_radius'), get('ticks_per_rev')
        if get('backend') == 'mock':
            profile = {'nominal': NOMINAL}.get(get('mock_profile'))
            if profile is None:
                import numpy as np
                strength = {'mild': 0.5, 'realistic': 1.0, 'harsh': 2.0}[get('mock_profile')]
                profile = sample_physics(np.random.default_rng(0), strength)
                self.get_logger().info(f'mock robot: {profile}')
            return MockHardware(radius, tpr, profile, clock=lambda: self.get_clock().now().nanoseconds * 1e-9)
        if get('backend') == 'gpio':
            with open(get('pins_file')) as f:
                pins = yaml.safe_load(f)
            return GpioHardware(pins, get('max_wheel_speed'), radius, tpr)
        raise ValueError("parameter 'backend' must be 'mock' or 'gpio'")

    def on_cmd(self, msg):
        v, w = safe_command(msg.linear.x, msg.angular.z, self.max_linear, self.max_angular)
        self.target = twist_to_wheels(v, w, self.separation)
        self.watchdog.feed(self.get_clock().now().nanoseconds * 1e-9)
        self.stopped_by_watchdog = False

    def on_timer(self):
        now = self.get_clock().now()
        if self.watchdog.expired(now.nanoseconds * 1e-9):
            if not self.stopped_by_watchdog and self.watchdog.last is not None:
                self.get_logger().warn('no /cmd_vel for too long: wheels stopped')
            self.stopped_by_watchdog = True
            self.target = (0.0, 0.0)
        self.hw.set_wheel_speeds(*self.target)

        ticks = self.hw.read_ticks()
        d_left = (ticks[0] - self.last_ticks[0]) * self.per_tick
        d_right = (ticks[1] - self.last_ticks[1]) * self.per_tick
        self.last_ticks = ticks
        d_centre, d_yaw = self.odom.update(d_left, d_right)
        # speeds from the last 1/RATE seconds (noisy because ticks are whole numbers: this is real life)
        self.v, self.w = d_centre * RATE, d_yaw * RATE
        self.publish(now)

    def publish(self, now):
        stamp = now.to_msg()
        sin_half, cos_half = math.sin(self.odom.yaw / 2.0), math.cos(self.odom.yaw / 2.0)
        msg = Odometry()
        msg.header.stamp = stamp
        msg.header.frame_id = 'odom'
        msg.child_frame_id = 'base_footprint'
        msg.pose.pose.position.x, msg.pose.pose.position.y = self.odom.x, self.odom.y
        msg.pose.pose.orientation.z, msg.pose.pose.orientation.w = sin_half, cos_half
        msg.twist.twist.linear.x, msg.twist.twist.angular.z = self.v, self.w
        self.odom_pub.publish(msg)
        if self.tf_pub:
            tf = TransformStamped()
            tf.header.stamp = stamp
            tf.header.frame_id, tf.child_frame_id = 'odom', 'base_footprint'
            tf.transform.translation.x, tf.transform.translation.y = self.odom.x, self.odom.y
            tf.transform.rotation.z, tf.transform.rotation.w = sin_half, cos_half
            self.tf_pub.sendTransform(tf)


def main():
    rclpy.init()
    node = RobotDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.hw.close()  # WHY always: a stopped program must not leave the wheels turning
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()

"""Lesson 11: test the driver in a running ROS 2 system. Start robot_driver.py first, then run this.

It checks four things: the robot moves when told to, stops by itself when commands stop (watchdog),
ignores a NaN command, and publishes odom at a sensible rate. Exit code 0 = all good.
"""
import math
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node


class Checker(Node):
    def __init__(self):
        super().__init__('check_driver')
        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_subscription(Odometry, 'odom', self.on_odom, 10)
        self.odom = None
        self.count = 0

    def on_odom(self, msg):
        self.odom = msg
        self.count += 1

    def spin_for(self, seconds, v=None, w=0.0):
        end = time.time() + seconds
        while time.time() < end:
            if v is not None:
                cmd = Twist()
                cmd.linear.x, cmd.angular.z = v, w
                self.pub.publish(cmd)
            rclpy.spin_once(self, timeout_sec=0.05)


def main():
    rclpy.init()
    node = Checker()
    failures = []
    node.spin_for(2.0)
    if node.odom is None:
        print('FAILED: no /odom. Is robot_driver.py running?')
        sys.exit(1)

    start = node.odom.pose.pose.position.x
    node.count = 0
    node.spin_for(2.0, v=0.2)
    moved = node.odom.pose.pose.position.x - start
    print(f'driving at 0.2 m/s for 2 s: moved {moved:.2f} m, odom rate {node.count / 2.0:.0f} Hz')
    if not 0.25 < moved < 0.5:
        failures.append(f'expected about 0.4 m of movement, got {moved:.2f}')
    if node.count / 2.0 < 30:
        failures.append('odom rate below 30 Hz')

    # Watchdog: stop sending. After cmd_timeout (0.5 s) plus a little, the wheels must be stopped.
    node.spin_for(1.5)
    before = node.odom.pose.pose.position.x
    node.spin_for(1.0)
    drift = node.odom.pose.pose.position.x - before
    print(f'1.5 s after the last command, the robot rolled {drift * 100:.1f} cm more in 1 s')
    if abs(drift) > 0.01:
        failures.append('the watchdog did not stop the robot')

    # A NaN command must not make the robot move
    before = node.odom.pose.pose.position.x
    node.spin_for(1.0, v=math.nan)
    if abs(node.odom.pose.pose.position.x - before) > 0.01:
        failures.append('a NaN command moved the robot')
    # A far too fast command must be clamped to max_linear (0.4 m/s)
    before = node.odom.pose.pose.position.x
    node.spin_for(2.0, v=5.0)
    speed = (node.odom.pose.pose.position.x - before) / 2.0
    print(f'asked for 5 m/s, drove at {speed:.2f} m/s')
    if speed > 0.45:
        failures.append(f'speed limit not enforced: {speed:.2f} m/s')

    print('PASS' if not failures else 'FAILED:\n  ' + '\n  '.join(failures))
    node.destroy_node()
    rclpy.try_shutdown()
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()

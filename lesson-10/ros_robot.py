"""Lesson 10: the real robot: Nav2 for go_to, plain /cmd_vel for rotating. Needs ROS 2 and a running Nav2."""
import math
import os
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

HERE = os.path.dirname(os.path.abspath(__file__))
# WHY: make_pose and wait_for_nav2 already exist in Lesson 6, reuse them
sys.path.insert(0, os.path.join(HERE, '..', 'lesson-6'))
from nav_goal import make_pose, wait_for_nav2  # noqa: E402

MAX_LINEAR = 0.5   # m/s: Nav2's stock limit, and the most we ever publish ourselves
MAX_ANGULAR = 1.0  # rad/s, same as the top of the allow-list


class Ros2Robot:
    def __init__(self):
        rclpy.init()
        self.nav = BasicNavigator()
        self.cmd_pub = self.nav.create_publisher(Twist, 'cmd_vel', 10)
        print('Waiting for Nav2 to be ready...')
        wait_for_nav2(self.nav)

    def go_to(self, x, y):
        self.nav.goToPose(make_pose(x, y))
        while not self.nav.isTaskComplete():
            rclpy.spin_once(self.nav, timeout_sec=0.5)
        ok = self.nav.getResult() == TaskResult.SUCCEEDED
        print('    arrived' if ok else '    could not get there')
        return ok

    def rotate(self, radians, speed):
        speed = min(abs(speed), MAX_ANGULAR)  # belt and braces: the allow-list already limits this
        duration = abs(radians) / speed
        cmd = Twist()
        cmd.angular.z = math.copysign(speed, radians)
        end = time.time() + duration
        while time.time() < end:
            self.cmd_pub.publish(cmd)
            rclpy.spin_once(self.nav, timeout_sec=0.05)
        self.cmd_pub.publish(Twist())  # zeros: stop turning
        return True

    def stop(self):
        self.nav.cancelTask()
        self.cmd_pub.publish(Twist())

    def wait(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            rclpy.spin_once(self.nav, timeout_sec=0.1)
        return True

    def close(self):
        self.nav.destroyNode()
        rclpy.try_shutdown()

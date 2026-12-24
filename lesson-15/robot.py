"""Lesson 15: the robot. Only this file touches ROS, and it only ever gets steps that passed your checker.

Both robots have go_to(x, y, keep_going) and turn(degrees, keep_going). keep_going() turns False the moment
stop is said; they ask it about 20 times a second and halt at once.
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TURN_SPEED = 0.6  # rad/s. The only speed this file ever chooses; Nav2 has its own limits.


class DryRunRobot:
    """No ROS: just writes down what it would do. seconds > 0 makes each move take that long."""

    def __init__(self, seconds=0.0):
        self.log = []
        self.seconds = seconds

    def _move(self, what, keep_going):
        end = time.monotonic() + self.seconds
        while time.monotonic() < end:
            if not keep_going():
                self.log.append(('halted', *what))
                return False
            time.sleep(0.02)
        if not keep_going():
            return False
        self.log.append(what)
        return True

    def go_to(self, x, y, keep_going):
        return self._move(('go_to', x, y), keep_going)

    def turn(self, degrees, keep_going):
        return self._move(('turn', degrees), keep_going)

    def close(self):
        pass


class Ros2Robot:
    def __init__(self):
        import rclpy
        from geometry_msgs.msg import Twist
        from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
        from nav_msgs.msg import Odometry
        sys.path.insert(0, os.path.join(HERE, '..', 'lesson-6'))
        from nav_goal import make_pose, wait_for_nav2  # reused from Lesson 6

        self.rclpy, self.Twist, self.TaskResult, self.make_pose = rclpy, Twist, TaskResult, make_pose
        from rclpy.signals import SignalHandlerOptions
        # WHY NO: Ctrl+C must reach commander.py, so it can cancel the drive before ROS shuts down
        rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
        self.nav = BasicNavigator()
        self.yaw = None
        self.nav.create_subscription(Odometry, 'odom', self._on_odom, 10)
        self.cmd = self.nav.create_publisher(Twist, 'cmd_vel', 10)
        print('Waiting for Nav2 to be ready...')
        wait_for_nav2(self.nav)

    def _on_odom(self, msg):
        q = msg.pose.pose.orientation
        self.yaw = 2 * math.atan2(q.z, q.w)

    def _spin(self):
        self.rclpy.spin_once(self.nav, timeout_sec=0.05)

    def _halt(self):
        # WHY several zeros for half a second: Nav2 may still publish while it cancels
        end = time.monotonic() + 0.5
        while time.monotonic() < end:
            self.cmd.publish(self.Twist())
            self._spin()

    def go_to(self, x, y, keep_going):
        if not keep_going():
            return False
        if not self.nav.goToPose(self.make_pose(x, y)):
            return False
        while not self.nav.isTaskComplete():
            if not keep_going():
                self.cmd.publish(self.Twist())
                self.nav.cancelTask()
                self._halt()
                return False
            self._spin()
        return self.nav.getResult() == self.TaskResult.SUCCEEDED

    def turn(self, degrees, keep_going):
        """Turn and measure with odometry (timing alone is wrong when the simulator runs slowly)."""
        while self.yaw is None and keep_going():
            self._spin()
        goal, turned, last = math.radians(abs(degrees)), 0.0, self.yaw
        deadline = time.monotonic() + 10 + 5 * goal / TURN_SPEED
        msg = self.Twist()
        msg.angular.z = math.copysign(TURN_SPEED, degrees)
        while turned < goal - 0.03 and time.monotonic() < deadline:
            if not keep_going():
                break
            self.cmd.publish(msg)
            self._spin()
            turned += abs(math.atan2(math.sin(self.yaw - last), math.cos(self.yaw - last)))
            last = self.yaw
        self._halt()
        return keep_going() and turned >= goal - 0.03

    def close(self):
        self.nav.destroyNode()
        self.rclpy.try_shutdown()

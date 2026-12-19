"""Score a follower inside ROS 2: it drives whatever answers /cmd_vel and /odom.

Start the robot first, in another terminal, then run `python3 score.py follower.py --backend ros`:
  - headless Gazebo (Lesson 4 world, no window):  ros2 launch ../lesson-4/sim.launch.py headless:=true
  - or the pretend ROS robot from Lesson 5:        python3 ../lesson-5/fake_robot.py

Time comes from the /odom message stamps, so a slow simulator does not change the score. The waypoints
are judged from the odometry position, the same rule as robot_sim.py.
"""
import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node

from metrics import REACH_TOL, ROUTES, score_trace
from robot_sim import clamp, load_follower

PERIOD = 0.05


def yaw_from_quaternion(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class Runner(Node):
    def __init__(self, follower, route):
        super().__init__('evolve_scorer')
        self.waypoints, self.limit = ROUTES[route]
        self.follower = follower
        self.ctl = follower.Controller(self.waypoints)
        self.pose = None
        self.stamp = None
        self.t0 = None
        self.origin = None
        self.last_t = None
        self.reached = 0
        self.trace = []
        self.finished = False
        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_subscription(Odometry, 'odom', self.on_odom, 10)
        self.create_timer(PERIOD, self.on_timer)

    def on_odom(self, msg):
        p = msg.pose.pose.position
        if self.origin is None:  # WHY: the route is measured from where the robot starts
            self.origin = (p.x, p.y, yaw_from_quaternion(msg.pose.pose.orientation))
        ox, oy, oyaw = self.origin
        dx, dy = p.x - ox, p.y - oy
        c, s = math.cos(-oyaw), math.sin(-oyaw)
        yaw = yaw_from_quaternion(msg.pose.pose.orientation) - oyaw
        self.pose = (c * dx - s * dy, s * dx + c * dy, yaw)
        self.stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9

    def on_timer(self):
        if self.pose is None or self.finished:
            return
        if self.t0 is None:
            self.t0 = self.stamp
        t = self.stamp - self.t0
        dt = PERIOD if self.last_t is None else max(1e-3, t - self.last_t)
        self.last_t = t
        x, y, yaw = self.pose
        self.trace.append((t, x, y))
        gx, gy = self.waypoints[self.reached]
        if math.hypot(gx - x, gy - y) < REACH_TOL:
            self.reached += 1
        if self.reached >= len(self.waypoints) or t >= self.limit:
            self.finished = True
            self.pub.publish(Twist())  # stop
            return
        v, w = self.ctl.update(x, y, yaw, dt)[:2]
        cmd = Twist()
        cmd.linear.x = clamp(v, self.follower.MAX_SPEED)
        cmd.angular.z = clamp(w, self.follower.MAX_TURN)
        self.pub.publish(cmd)


def evaluate_file(path, route='square', wall_limit=120.0):
    follower = load_follower(path)
    rclpy.init()
    node = Runner(follower, route)
    start = time.monotonic()
    try:
        while rclpy.ok() and not node.finished and time.monotonic() - start < wall_limit:
            rclpy.spin_once(node, timeout_sec=0.1)
        node.pub.publish(Twist())
    finally:
        got_odom = node.pose is not None
        node.destroy_node()
        rclpy.try_shutdown()
    if not got_odom:
        raise RuntimeError('no /odom received: is the simulator running? (see the top of score_ros.py)')
    result = score_trace(node.trace, node.reached, len(node.waypoints), node.waypoints, node.limit)
    result['backend'] = 'ros'
    result['timed_out'] = not node.finished
    return result

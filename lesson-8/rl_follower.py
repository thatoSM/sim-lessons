"""Lesson 8: the Lesson 5 follower node, but the brain is a trained RL policy instead of a PID.

Same topics (/odom in, /cmd_vel out) and same waypoint parameter, so it works with Gazebo (Lesson 4)
or the pretend robot (lesson-5/fake_robot.py).
"""
import math
import os

import rclpy
from env import MAX_SPEED
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from policy import RLController, load_model
from rclpy.node import Node

HERE = os.path.dirname(os.path.abspath(__file__))
PERIOD = 0.05  # 20 Hz, the same step the policy was trained with (DT in env.py)


def yaw_from_quaternion(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class RLFollower(Node):
    def __init__(self):
        super().__init__('rl_follower')
        self.declare_parameter('model', os.path.join(HERE, 'models', 'ppo_goto.zip'))
        self.declare_parameter('waypoints', [2.0, 0.0, 2.0, 2.0, 0.0, 2.0, 0.0, 0.0])
        self.declare_parameter('tolerance', 0.1)

        flat = self.get_parameter('waypoints').value
        points = list(zip(flat[0::2], flat[1::2]))
        model_path = self.get_parameter('model').value
        self.get_logger().info(f'loading policy {model_path}')
        self.ctl = RLController(load_model(model_path), points,
                                tolerance=self.get_parameter('tolerance').value)
        self.pose = None
        self.announced_done = False
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_subscription(Odometry, 'odom', self.on_odom, 10)
        self.create_timer(PERIOD, self.on_timer)

    def on_odom(self, msg):
        p = msg.pose.pose.position
        self.pose = (p.x, p.y, yaw_from_quaternion(msg.pose.pose.orientation))

    def on_timer(self):
        if self.pose is None:
            return  # no odometry yet: is the simulation running?
        x, y, yaw = self.pose
        speed, turn, reached = self.ctl.update(x, y, yaw, PERIOD)
        if reached:
            self.get_logger().info(
                f'reached waypoint {self.ctl.index} of {len(self.ctl.waypoints)} at x={x:.2f} y={y:.2f}')
        if self.ctl.done and not self.announced_done:
            self.announced_done = True
            self.get_logger().info('all waypoints done, stopping')
        cmd = Twist()
        cmd.linear.x = min(speed, MAX_SPEED)  # belt and braces: never faster than the training limit
        cmd.angular.z = turn
        self.cmd_pub.publish(cmd)


def main():
    rclpy.init()
    node = RLFollower()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

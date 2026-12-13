"""Lesson 5 exercise: follow the straight line y = LINE_Y with a PID controller.

Fill in each TODO. Test without Gazebo: python3 -m unittest discover tests (from lesson-5).
Run in the simulator (after `ros2 launch ../lesson-4/sim.launch.py`): python3 exercise/line_follower.py
"""
import os
import sys

# WHY: pid.py lives one folder up, and Python only looks in this file's own folder by default
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pid import PID

LINE_Y = 1.0
SPEED = 0.3


class LineController:
    def __init__(self, line_y=LINE_Y, speed=SPEED):
        self.line_y = line_y
        self.speed = speed
        # TODO 3 (after 1 and 2 work): tune these. What happens with kd=0.0?
        self.last_error = 0.0
        self.pid = PID(kp=1.0, ki=0.0, kd=3.0, out_limit=1.5)

    def update(self, x, y, yaw, dt):
        """Return (forward speed, turn rate). The line runs along +x at height line_y."""
        # TODO 1: error = how far the robot is from the line (line_y minus y).
        #         Positive means the line is to our left.
        error = 0.0
        self.last_error = error  # handy to print while debugging
        # TODO 2: turn = what the PID says to do about that error: self.pid.update(error, dt)
        turn = 0.0
        return self.speed, turn


def main():
    # WHY imported here: the tests import this file on a machine without ROS
    import rclpy
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from rclpy.node import Node

    class LineNode(Node):
        def __init__(self):
            super().__init__('line_follower')
            self.ctl = LineController()
            self.pose = None
            self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
            self.create_subscription(Odometry, 'odom', self.on_odom, 10)
            self.create_timer(0.05, self.on_timer)

        def on_odom(self, msg):
            self.pose = (msg.pose.pose.position.x, msg.pose.pose.position.y, 0.0)

        def on_timer(self):
            if self.pose is None:
                return
            cmd = Twist()
            cmd.linear.x, cmd.angular.z = self.ctl.update(*self.pose, 0.05)
            self.pub.publish(cmd)

    rclpy.init()
    node = LineNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

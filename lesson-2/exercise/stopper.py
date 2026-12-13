"""Lesson 2 exercise: drive forward and STOP when x passes 8.0.

Fill in each TODO. Run it with:  python3 stopper.py
The file already passes the lint check, so you can run it at any time.
"""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from turtlesim.msg import Pose

STOP_X = 8.0


class Stopper(Node):
    def __init__(self):
        super().__init__('stopper')
        self.cmd_pub = self.create_publisher(Twist, 'turtle1/cmd_vel', 10)
        self.create_subscription(Pose, 'turtle1/pose', self.on_pose, 10)

    def on_pose(self, msg):
        cmd = Twist()
        # TODO 1: if msg.x is below STOP_X, set cmd.linear.x to 1.0 (drive)
        # TODO 2: otherwise leave cmd as it is (all zeros means stop)
        # TODO 3: publish cmd with self.cmd_pub
        del cmd  # remove this line once you use cmd


def main():
    rclpy.init()
    node = Stopper()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

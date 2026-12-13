"""Lesson 2 exercise SOLUTION. Only open this after you have tried it yourself."""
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
        if msg.x < STOP_X:
            cmd.linear.x = 1.0
        self.cmd_pub.publish(cmd)  # a Twist of zeros tells the turtle to stop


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

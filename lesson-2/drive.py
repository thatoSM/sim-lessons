"""Lesson 2: drive turtlesim by publishing to cmd_vel, and read its pose."""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from turtlesim.msg import Pose

# The turtle's world is 11 x 11. Turn when closer than this to an edge.
MARGIN = 1.5


class Driver(Node):
    def __init__(self):
        super().__init__('driver')
        self.cmd_pub = self.create_publisher(Twist, 'turtle1/cmd_vel', 10)
        self.create_subscription(Pose, 'turtle1/pose', self.on_pose, 10)
        self.pose = None  # stays None until the first pose arrives
        self.create_timer(0.1, self.on_timer)  # decide what to do 10 times a second
        self.create_timer(1.0, self.on_report)

    def on_pose(self, msg):
        self.pose = msg

    def near_wall(self):
        p = self.pose
        return (p.x < MARGIN or p.x > 11.0 - MARGIN
                or p.y < MARGIN or p.y > 11.0 - MARGIN)

    def on_timer(self):
        if self.pose is None:
            return  # turtlesim is not running yet
        cmd = Twist()
        if self.near_wall():
            # Turn AND creep forward: spinning on the spot would never leave the margin
            cmd.linear.x = 0.5
            cmd.angular.z = 1.5  # radians per second
        else:
            cmd.linear.x = 1.0  # forward (units per second)
        self.cmd_pub.publish(cmd)

    def on_report(self):
        if self.pose is not None:
            p = self.pose
            self.get_logger().info(
                f'x={p.x:.2f} y={p.y:.2f} heading={p.theta:.2f}')


def main():
    rclpy.init()
    node = Driver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

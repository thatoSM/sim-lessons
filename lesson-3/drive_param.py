"""Lesson 3: like Lesson 2's drive.py, but speed and margin are parameters."""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from turtlesim.msg import Pose


class Driver(Node):
    def __init__(self):
        super().__init__('driver')
        # declare_parameter(name, default). Without declaring, ROS refuses to set it.
        self.declare_parameter('speed', 1.0)
        self.declare_parameter('margin', 1.5)
        self.cmd_pub = self.create_publisher(Twist, 'turtle1/cmd_vel', 10)
        self.create_subscription(Pose, 'turtle1/pose', self.on_pose, 10)
        self.pose = None
        self.create_timer(0.1, self.on_timer)

    def on_pose(self, msg):
        self.pose = msg

    def on_timer(self):
        if self.pose is None:
            return
        # Read each time so `ros2 param set` changes take effect while running
        speed = self.get_parameter('speed').value
        margin = self.get_parameter('margin').value
        p = self.pose
        near_wall = (p.x < margin or p.x > 11.0 - margin
                     or p.y < margin or p.y > 11.0 - margin)
        cmd = Twist()
        if near_wall:
            cmd.linear.x = speed / 2  # creep while turning, or it never leaves the margin
            cmd.angular.z = 1.5
        else:
            cmd.linear.x = speed
        self.cmd_pub.publish(cmd)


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

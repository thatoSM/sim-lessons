"""Lesson 1 exercise SOLUTION. Only open this after you have tried it yourself."""
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Shouter(Node):
    def __init__(self):
        super().__init__('shouter')
        self.publisher = self.create_publisher(String, 'shout', 10)
        self.create_subscription(String, 'chatter', self.on_message, 10)

    def on_message(self, msg):
        out = String()
        out.data = msg.data.upper()
        self.publisher.publish(out)


def main():
    rclpy.init()
    node = Shouter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

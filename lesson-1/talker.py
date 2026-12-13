"""Lesson 1: a node that publishes a message every second."""
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Talker(Node):
    def __init__(self):
        super().__init__('talker')  # the name other nodes see
        # Topic '/chatter', queue size 10 (messages kept if a listener is slow)
        self.publisher = self.create_publisher(String, 'chatter', 10)
        self.count = 0
        self.create_timer(1.0, self.on_timer)  # call on_timer every 1 second

    def on_timer(self):
        msg = String()
        msg.data = f'Hello from Python: {self.count}'
        self.publisher.publish(msg)
        self.get_logger().info(f'Publishing: "{msg.data}"')
        self.count += 1


def main():
    rclpy.init()
    node = Talker()
    try:
        rclpy.spin(node)  # keep running and let timers/callbacks fire
    except KeyboardInterrupt:
        pass  # Ctrl+C is the normal way to stop
    node.destroy_node()
    rclpy.try_shutdown()  # tolerant: the Ctrl+C signal may already have shut it down


if __name__ == '__main__':
    main()

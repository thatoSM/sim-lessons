"""Lesson 1 exercise: listen on /chatter, publish the text in CAPITALS on /shout.

Fill in each TODO. Run it with:  python3 shouter.py
The file already passes the lint check, so you can run it at any time.
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import String  # noqa: F401  (you need it for the TODOs)


class Shouter(Node):
    def __init__(self):
        super().__init__('shouter')
        # TODO 1: create a publisher for String messages on the topic 'shout'
        self.publisher = None
        # TODO 2: create a subscription to 'chatter' that calls self.on_message
        # (hint: look at listener.py)

    def on_message(self, msg):
        # TODO 3: make a new String, put msg.data.upper() in its .data, publish it
        pass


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

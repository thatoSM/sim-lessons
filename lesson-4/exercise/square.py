"""Lesson 4 exercise: drive the robot in a square using only cmd_vel (no odometry).

Fill in each TODO. Run it (after `ros2 launch sim.launch.py` is running) with:
    python3 exercise/square.py
The file already passes the lint check, so you can run it at any time.
"""
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node

SIDE = 1.0         # metres per side
SPEED = 0.2        # metres per second
TURN_SPEED = 0.5   # radians per second

# TODO 1: how many seconds does one side take? (distance / speed)
SIDE_SECONDS = 0.0
# TODO 2: how many seconds to turn 90 degrees? (angle in radians / turn speed). 90 degrees is about 1.5708 radians.
TURN_SECONDS = 0.0


class SquareDriver(Node):
    def __init__(self):
        super().__init__('square_driver')
        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.start = self.get_clock().now()
        self.create_timer(0.05, self.on_timer)

    def on_timer(self):
        t = (self.get_clock().now() - self.start).nanoseconds / 1e9
        period = SIDE_SECONDS + TURN_SECONDS
        if period <= 0.0:
            return  # you have not filled in the TODOs yet
        sides_done = int(t // period)
        cmd = Twist()
        if sides_done >= 4:
            pass  # a Twist() with all zeros means stop
        elif t % period < SIDE_SECONDS:
            cmd.linear.x = SPEED
        else:
            # TODO 3: turn on the spot: set cmd.angular.z to TURN_SPEED
            pass
        self.pub.publish(cmd)


def main():
    rclpy.init()
    node = SquareDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

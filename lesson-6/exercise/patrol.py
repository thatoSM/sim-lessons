"""Lesson 6 exercise: make the robot patrol three spots and come home.

Fill in each TODO. With `ros2 launch nav.launch.py` running (or nav_fake.launch.py), run:
    python3 exercise/patrol.py
"""
import os
import sys

import rclpy
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

# WHY: make_pose lives one folder up in nav_goal.py
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from nav_goal import make_pose, wait_for_nav2  # noqa: E402

HOME = (-3.0, -2.0)
# TODO 1: add two more (x, y) spots. They must be on free floor: look at map/map.pgm or RViz.
SPOTS = [(-3.5, 3.0)]


def go(navigator, x, y):
    """Drive to (x, y) and return True if we arrived."""
    navigator.goToPose(make_pose(x, y))
    while not navigator.isTaskComplete():
        rclpy.spin_once(navigator, timeout_sec=0.5)
    return navigator.getResult() == TaskResult.SUCCEEDED


def main():
    rclpy.init()
    navigator = BasicNavigator()
    wait_for_nav2(navigator)

    # TODO 2: visit every spot in SPOTS in order using go(). If go() returns False, print a
    #         message and stop the patrol with `break`.
    # TODO 3: after the loop, go back to HOME.

    navigator.destroyNode()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

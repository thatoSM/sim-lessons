"""Lesson 6 exercise SOLUTION: make the robot patrol three spots and come home.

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
SPOTS = [(-3.5, 3.0), (3.5, -3.0), (3.5, 3.0)]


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

    ok = True
    for i, (x, y) in enumerate(SPOTS, start=1):
        print(f'Spot {i} of {len(SPOTS)}: ({x}, {y})')
        if not go(navigator, x, y):
            print('Could not reach it, ending the patrol.')
            ok = False
            break
    else:
        # for/else: this runs only when the loop finished WITHOUT break
        print('Patrol done, going home')
        ok = go(navigator, *HOME)

    navigator.destroyNode()
    rclpy.try_shutdown()
    sys.exit(0 if ok else 1)  # a non-zero exit lets CI notice a failed patrol


if __name__ == '__main__':
    main()

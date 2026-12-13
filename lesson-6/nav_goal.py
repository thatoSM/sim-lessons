"""Lesson 6: send Nav2 a goal and watch it drive there.  Usage: python3 nav_goal.py X Y [YAW]"""
import math
import sys

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def make_pose(x, y, yaw=0.0):
    pose = PoseStamped()
    pose.header.frame_id = 'map'  # goals are positions on the MAP, not relative to the robot
    # WHY no timestamp: an empty stamp means "latest transform"; a wall-clock stamp would not
    # match Gazebo's simulated clock
    pose.pose.position.x = x
    pose.pose.position.y = y
    pose.pose.orientation.z = math.sin(yaw / 2.0)
    pose.pose.orientation.w = math.cos(yaw / 2.0)
    return pose


def wait_for_nav2(navigator):
    """Block until Nav2 is up AND AMCL has said where the robot is."""
    # WHY the odd argument: with the default, waitUntilNav2Active() re-sends a made-up start pose of
    # (0, 0), which would move AMCL's guess of where the robot is. 'robot_localization' makes it
    # skip that step. Nav2 itself still uses AMCL; we wait for AMCL's first answer ourselves below.
    navigator.waitUntilNav2Active(localizer='robot_localization')
    while not navigator.initial_pose_received:  # becomes True when AMCL publishes amcl_pose
        rclpy.spin_once(navigator, timeout_sec=0.5)


def main():
    x = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    y = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    yaw = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0

    rclpy.init()
    navigator = BasicNavigator()
    print('Waiting for Nav2 to be ready (map, localization, planner, controller)...')
    wait_for_nav2(navigator)

    print(f'Going to x={x} y={y} yaw={yaw}')
    navigator.goToPose(make_pose(x, y, yaw))
    while not navigator.isTaskComplete():
        feedback = navigator.getFeedback()
        if feedback:
            print(f'  {feedback.distance_remaining:.2f} m to go')
        rclpy.spin_once(navigator, timeout_sec=1.0)

    result = navigator.getResult()
    if result == TaskResult.SUCCEEDED:
        print('Arrived!')
    elif result == TaskResult.CANCELED:
        print('Goal was canceled.')
    else:
        print('Goal FAILED. See "Common problems" in LESSON_6.md.')
    navigator.destroyNode()
    rclpy.try_shutdown()
    sys.exit(0 if result == TaskResult.SUCCEEDED else 1)


if __name__ == '__main__':
    main()

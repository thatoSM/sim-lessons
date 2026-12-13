"""Lesson 6: send Nav2 a goal and watch it drive there.  Usage: python3 nav_goal.py X Y [YAW]"""
import math
import sys

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from nav_params import START_X, START_Y, START_YAW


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


def main():
    x = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    y = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    yaw = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0

    rclpy.init()
    navigator = BasicNavigator()
    # WHY: waitUntilNav2Active() keeps re-sending this pose until AMCL answers. Without it, it would send
    # (0, 0), which is the wrong place for our robot.
    navigator.setInitialPose(make_pose(START_X, START_Y, START_YAW))
    print('Waiting for Nav2 to be ready (map, localization, planner, controller)...')
    navigator.waitUntilNav2Active()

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

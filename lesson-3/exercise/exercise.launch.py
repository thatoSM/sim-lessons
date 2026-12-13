"""Lesson 3 exercise: launch turtlesim and the driver, setting parameters directly.

Goal: speed 3.0 and margin 3.0, WITHOUT using params.yaml.
Fill in each TODO. Run it from the lesson-3 folder with:
    ros2 launch exercise/exercise.launch.py
The file already passes the lint check, so you can run it at any time.
"""
import os

from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node

HERE = os.path.dirname(os.path.abspath(__file__))
# The driver script lives one folder up
DRIVER = os.path.join(HERE, '..', 'drive_param.py')


def generate_launch_description():
    return LaunchDescription([
        Node(package='turtlesim', executable='turtlesim_node', name='sim'),
        ExecuteProcess(
            # TODO 1: after DRIVER add '--ros-args', '-p', 'speed:=3.0'
            # TODO 2: add another '-p', 'margin:=3.0' pair
            cmd=['python3', DRIVER],
            output='screen',
        ),
    ])

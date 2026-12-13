"""Lesson 3 exercise SOLUTION. Only open this after you have tried it yourself."""
import os

from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node

HERE = os.path.dirname(os.path.abspath(__file__))
# Same trick as the exercise: the driver lives one folder up
DRIVER = os.path.join(HERE, '..', 'drive_param.py')


def generate_launch_description():
    return LaunchDescription([
        Node(package='turtlesim', executable='turtlesim_node', name='sim'),
        ExecuteProcess(
            cmd=['python3', DRIVER, '--ros-args',
                 '-p', 'speed:=3.0', '-p', 'margin:=3.0'],
            output='screen',
        ),
    ])

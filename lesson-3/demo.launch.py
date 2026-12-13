"""Lesson 3: start turtlesim and our driver together with one command."""
import os

from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node

# WHY: our script is a plain file, not an installed ROS package, so we find it by path
HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='turtlesim',
            executable='turtlesim_node',
            name='sim',
        ),
        ExecuteProcess(
            cmd=['python3', os.path.join(HERE, 'drive_param.py'),
                 '--ros-args', '--params-file', os.path.join(HERE, 'params.yaml')],
            output='screen',
        ),
    ])

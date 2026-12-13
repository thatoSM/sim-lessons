"""Lesson 7: start the C++ follower with the settings in config/params.yaml."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    params = os.path.join(get_package_share_directory('follower_cpp'), 'config', 'params.yaml')
    return LaunchDescription([
        Node(
            package='follower_cpp',
            executable='follow_waypoints',
            name='follower',
            parameters=[params, {'use_sim_time': True}],
            output='screen',
        ),
    ])

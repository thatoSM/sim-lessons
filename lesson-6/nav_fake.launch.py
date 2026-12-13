"""Lesson 6 (backup): the same Nav2 setup but with a pretend robot and lidar instead of Gazebo.

Use it when Gazebo is slow or will not start on your PC, and for the automatic CI test.
"""
import os
import sys

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from nav_params import write_patched_params  # noqa: E402


def generate_launch_description():
    with open(os.path.join(HERE, 'robot.urdf')) as f:
        robot_description = f.read()
    nav2_dir = get_package_share_directory('nav2_bringup')

    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': ParameterValue(robot_description, value_type=str)}],
    )

    fake_world = ExecuteProcess(
        cmd=['python3', os.path.join(HERE, 'fake_world.py')], output='screen')

    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_dir, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': os.path.join(HERE, 'map', 'map.yaml'),
            'params_file': write_patched_params(
                os.path.join(nav2_dir, 'params', 'nav2_params.yaml')),
            'use_sim_time': 'false',  # no Gazebo clock here, so everything uses the wall clock
            'autostart': 'true',
        }.items(),
    )
    return LaunchDescription([state_publisher, fake_world, nav2])

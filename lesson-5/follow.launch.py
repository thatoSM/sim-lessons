"""Lesson 5: start the Lesson 4 simulation and the waypoint follower together."""
import os

from launch import LaunchDescription
from launch.actions import ExecuteProcess, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource

HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description():
    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(HERE, '..', 'lesson-4', 'sim.launch.py')))
    follower = ExecuteProcess(
        cmd=['python3', os.path.join(HERE, 'follow_waypoints.py'),
             '--ros-args', '--params-file', os.path.join(HERE, 'params.yaml'),
             '-p', 'use_sim_time:=true'],
        output='screen',
    )
    # WHY wait 15 s: Gazebo needs time to start and spawn the robot. The follower also waits for /odom.
    return LaunchDescription([sim, TimerAction(period=15.0, actions=[follower])])

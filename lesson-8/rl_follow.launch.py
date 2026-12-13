"""Lesson 8: start the Lesson 4 simulation and the RL follower together."""
import os

from launch import LaunchDescription
from launch.actions import ExecuteProcess, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource

HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description():
    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(HERE, '..', 'lesson-4', 'sim.launch.py')))
    follower = ExecuteProcess(
        cmd=['python3', os.path.join(HERE, 'rl_follower.py'), '--ros-args', '-p', 'use_sim_time:=true'],
        output='screen',
    )
    # WHY wait 15 s: same as Lesson 5, Gazebo needs time to spawn the robot
    return LaunchDescription([sim, TimerAction(period=15.0, actions=[follower])])

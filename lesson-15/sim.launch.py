"""Lesson 15: the Lesson 6 room, robot and Nav2, with choices that save graphics memory.

    ros2 launch lesson-15/sim.launch.py                 Gazebo window
    ros2 launch lesson-15/sim.launch.py gui:=false      no window (least memory)
    ros2 launch lesson-15/sim.launch.py rviz:=true      also the map view
"""
import os
import sys

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

LESSON_6 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lesson-6')
sys.path.insert(0, LESSON_6)
from nav_params import START_X, START_Y, START_YAW, write_patched_params  # noqa: E402


def generate_launch_description():
    with open(os.path.join(LESSON_6, 'robot.urdf')) as f:
        robot_description = f.read()
    nav2_dir = get_package_share_directory('nav2_bringup')
    world = os.path.join(LESSON_6, 'world.sdf')
    gz_launch = PythonLaunchDescriptionSource(os.path.join(
        get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py'))

    window = IncludeLaunchDescription(
        gz_launch, launch_arguments={'gz_args': f'-r {world}'}.items(),
        condition=IfCondition(LaunchConfiguration('gui')))
    no_window = IncludeLaunchDescription(
        gz_launch, launch_arguments={'gz_args': f'-r -s --headless-rendering {world}'}.items(),
        condition=UnlessCondition(LaunchConfiguration('gui')))

    state_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher',
        parameters=[{'robot_description': ParameterValue(robot_description, value_type=str),
                     'use_sim_time': True}])
    spawn = Node(
        package='ros_gz_sim', executable='create',
        arguments=['-world', 'room', '-topic', 'robot_description', '-name', 'bot',
                   '-x', str(START_X), '-y', str(START_Y), '-z', '0.05', '-Y', str(START_YAW)])
    bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge', output='screen',
        arguments=['/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
                   '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
                   '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
                   '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
                   '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan'])
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_dir, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': os.path.join(LESSON_6, 'map', 'map.yaml'),
            'params_file': write_patched_params(os.path.join(nav2_dir, 'params', 'nav2_params.yaml')),
            'use_sim_time': 'true',
            'autostart': 'true',
        }.items())
    rviz = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_dir, 'launch', 'rviz_launch.py')),
        condition=IfCondition(LaunchConfiguration('rviz')))

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('rviz', default_value='false'),
        window, no_window, state_publisher, spawn, bridge, nav2, rviz])

"""Lesson 6: Gazebo room + robot with lidar + Nav2 + RViz, all in one command."""
import os
import sys

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # WHY: so `import nav_params` works when launched by file path
from nav_params import START_X, START_Y, START_YAW, write_patched_params  # noqa: E402


def generate_launch_description():
    with open(os.path.join(HERE, 'robot.urdf')) as f:
        robot_description = f.read()
    nav2_dir = get_package_share_directory('nav2_bringup')

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': '-r ' + os.path.join(HERE, 'world.sdf')}.items(),
    )

    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': ParameterValue(robot_description, value_type=str),
                     'use_sim_time': True}],
    )

    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-world', 'room', '-topic', 'robot_description', '-name', 'bot',
                   '-x', str(START_X), '-y', str(START_Y), '-z', '0.05', '-Y', str(START_YAW)],
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',  # NEW: the lidar
        ],
        output='screen',
    )

    # Nav2's own launch file does the hard work: map server, AMCL, planner, controller, ...
    stock_params = os.path.join(nav2_dir, 'params', 'nav2_params.yaml')
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_dir, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': os.path.join(HERE, 'map', 'map.yaml'),
            'params_file': write_patched_params(stock_params),
            'use_sim_time': 'true',
            'autostart': 'true',
        }.items(),
    )

    rviz = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_dir, 'launch', 'rviz_launch.py')))

    return LaunchDescription([gz_sim, state_publisher, spawn, bridge, nav2, rviz])

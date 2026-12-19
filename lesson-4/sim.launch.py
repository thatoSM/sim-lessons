"""Lesson 4: start Gazebo, put the robot in it, and bridge cmd_vel / odom / tf / clock to ROS 2."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description():
    with open(os.path.join(HERE, 'robot.urdf')) as f:
        robot_description = f.read()

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')),
        # -r = start running (not paused). -s = server only: no window, for scoring runs (Lesson 12)
        launch_arguments={'gz_args': [
            PythonExpression(["'-r -s ' if '", LaunchConfiguration('headless'), "' == 'true' else '-r '"]),
            os.path.join(HERE, 'world.sdf')]}.items(),
    )

    # Publishes the fixed frames (base_footprint -> base_link ...) from the URDF to /tf_static
    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        # WHY ParameterValue(str): otherwise ROS tries to parse the URDF text as YAML and fails
        parameters=[{'robot_description': ParameterValue(robot_description, value_type=str),
                     'use_sim_time': True}],
    )

    # Reads /robot_description and asks Gazebo to create the robot in the world named "empty"
    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-world', 'empty', '-topic', 'robot_description', '-name', 'bot', '-z', '0.05'],
    )

    # Syntax: topic@ROS_type<direction>Gazebo_type.  ] = ROS to Gazebo,  [ = Gazebo to ROS
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
        ],
        output='screen',
    )

    headless = DeclareLaunchArgument('headless', default_value='false',
                                     description='true = no Gazebo window (server only)')

    return LaunchDescription([headless, gz_sim, state_publisher, spawn, bridge])

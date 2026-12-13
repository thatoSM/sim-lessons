"""Lesson 9: Gazebo room + robot with a camera + the detector node. (The Lesson 6 room, without Nav2.)

Arguments:  model:=/path/to/model.onnx  names:=/path/to/names  use_gpu:=true
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description():
    with open(os.path.join(HERE, 'robot.urdf')) as f:
        robot_description = f.read()

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')),
        # the room from Lesson 6; its world is named "room"
        launch_arguments={'gz_args': '-r ' + os.path.join(HERE, '..', 'lesson-6', 'world.sdf')}.items(),
    )
    state_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher',
        parameters=[{'robot_description': ParameterValue(robot_description, value_type=str),
                     'use_sim_time': True}],
    )
    spawn = Node(
        package='ros_gz_sim', executable='create',
        arguments=['-world', 'room', '-topic', 'robot_description', '-name', 'bot',
                   '-x', '-3.0', '-y', '-2.0', '-z', '0.05'],
    )
    bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge',
        arguments=[
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            '/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image',  # NEW: the camera
        ],
        output='screen',
    )
    args = [
        DeclareLaunchArgument('model', default_value=os.path.join(HERE, 'models', 'dummy.onnx')),
        DeclareLaunchArgument('names', default_value=os.path.join(HERE, 'road_scene.names')),
        DeclareLaunchArgument('use_gpu', default_value='false'),
    ]
    detector = ExecuteProcess(
        cmd=['python3', os.path.join(HERE, 'detector_node.py'), '--ros-args',
             '-p', ['model:=', LaunchConfiguration('model')],
             '-p', ['names:=', LaunchConfiguration('names')],
             '-p', ['use_gpu:=', LaunchConfiguration('use_gpu')],
             '-p', 'use_sim_time:=true'],
        output='screen',
    )
    # WHY wait 15 s: Gazebo needs time to start and spawn the robot
    return LaunchDescription(args + [gz_sim, state_publisher, spawn, bridge,
                                      TimerAction(period=15.0, actions=[detector])])

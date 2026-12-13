"""Lesson 6: take Nav2's own parameter file and change only what OUR robot needs.

We read the file that came with your Nav2 install (not a copy, so it always matches your
version), change a few values, and write the result to a temporary file for the launch file.
"""
import os
import tempfile

import yaml

# Where the robot is when Gazebo spawns it, in map coordinates (see SPAWN in nav.launch.py)
START_X, START_Y, START_YAW = -3.0, -2.0, 0.0
ROBOT_RADIUS = 0.3  # our body is 0.5 x 0.3 m, so a circle of 0.3 m around the centre covers it


def patched_params(stock_path):
    with open(stock_path) as f:
        params = yaml.safe_load(f)

    amcl = params['amcl']['ros__parameters']
    # Without this, AMCL waits for you to click "2D Pose Estimate" in RViz
    amcl['set_initial_pose'] = True
    amcl['initial_pose'] = {'x': START_X, 'y': START_Y, 'z': 0.0, 'yaw': START_YAW}

    params['local_costmap']['local_costmap']['ros__parameters']['robot_radius'] = ROBOT_RADIUS
    params['global_costmap']['global_costmap']['ros__parameters']['robot_radius'] = ROBOT_RADIUS
    return params


def write_patched_params(stock_path):
    out = os.path.join(tempfile.gettempdir(), 'sim_lessons_nav2_params.yaml')
    with open(out, 'w') as f:
        yaml.safe_dump(patched_params(stock_path), f)
    return out

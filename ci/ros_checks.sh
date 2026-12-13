#!/usr/bin/env bash
# Checks that run inside a real ROS 2 Jazzy container (no GPU, no window, no simulation).
# They prove the files parse and that every package/executable name we use really exists.
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail

echo "== XML is well formed"
xmllint --noout lesson-4/robot.urdf lesson-4/world.sdf

echo "== URDF is valid"
check_urdf lesson-4/robot.urdf

echo "== Gazebo accepts the world, and converts the URDF to SDF"
gz sdf -k lesson-4/world.sdf
gz sdf -p lesson-4/robot.urdf | tee /tmp/robot.sdf
grep -q "gz::sim::systems::DiffDrive" /tmp/robot.sdf

echo "== Executables used by the launch files exist"
ros2 pkg executables ros_gz_sim | grep -q " create$"
ros2 pkg executables ros_gz_bridge | grep -q " parameter_bridge$"
ros2 pkg executables robot_state_publisher | grep -q " robot_state_publisher$"

echo "== Launch files load and list their arguments"
ros2 launch lesson-4/sim.launch.py --show-args

echo "== Lesson 4 and 5 nodes start under real ROS (stopped after 5 s with Ctrl+C)"
timeout --preserve-status -s INT 5 python3 lesson-4/read_odom.py
timeout --preserve-status -s INT 5 python3 lesson-4/exercise/square.py
timeout --preserve-status -s INT 5 python3 lesson-4/solution_try_first_before_opening/square.py
ros2 launch lesson-5/follow.launch.py --show-args

echo "== Lesson 5: follower + fake robot drive a small square in real ROS (no Gazebo)"
python3 lesson-5/fake_robot.py &
FAKE=$!
timeout -s INT 40 python3 lesson-5/follow_waypoints.py --ros-args \
  --params-file lesson-5/params.yaml -p 'waypoints:=[1.0, 0.0, 1.0, 1.0]' 2>&1 | tee /tmp/follower.log || true
kill "$FAKE" || true  # WHY plain kill: background jobs in a script ignore Ctrl+C
grep -q "all waypoints done" /tmp/follower.log

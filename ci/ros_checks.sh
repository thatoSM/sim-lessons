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

echo "== Lesson 6: files parse"
xmllint --noout lesson-6/robot.urdf lesson-6/world.sdf
check_urdf lesson-6/robot.urdf
gz sdf -k lesson-6/world.sdf
gz sdf -p lesson-6/robot.urdf | tee /tmp/robot6.sdf
grep -q "gpu_lidar" /tmp/robot6.sdf
grep -q "<gz_frame_id>lidar_link</gz_frame_id>" /tmp/robot6.sdf
ros2 launch lesson-6/nav.launch.py --show-args
python3 -c "
import sys; sys.path.insert(0, 'lesson-6')
import nav_goal, nav_params
sys.path.insert(0, 'lesson-6/exercise'); import patrol
print('imports ok')"

echo "== Lesson 6: Nav2 + pretend robot (no Gazebo): send a goal and wait for SUCCEEDED"
ros2 launch lesson-6/nav_fake.launch.py > /tmp/nav_fake.log 2>&1 &
NAV=$!
# WHY || status=$?: print the Nav2 log if the goal fails, then fail
status=0
timeout 300 python3 lesson-6/nav_goal.py 3.0 2.0 || status=$?
if [ "$status" -ne 0 ]; then tail -n 80 /tmp/nav_fake.log; fi
if [ "$status" -eq 0 ]; then
  echo "== Lesson 6: the exercise solution (patrol) works too"
  timeout 400 python3 lesson-6/solution_try_first_before_opening/patrol.py || status=$?
  if [ "$status" -ne 0 ]; then tail -n 80 /tmp/nav_fake.log; fi
fi
kill "$NAV" || true
pkill -f nav2 || true
exit "$status"

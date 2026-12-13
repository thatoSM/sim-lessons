#!/usr/bin/env bash
# Lesson 7 checks inside a real ROS 2 Jazzy container: build, unit-test, benchmark and run the C++ package.
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail

REPO=$(pwd)
WS=/tmp/ws
BIN=$WS/install/follower_cpp/lib/follower_cpp

echo "== colcon build (the same commands as LESSON_7.md)"
rm -rf "$WS" && mkdir -p "$WS/src"
cp -r lesson-7/follower_cpp "$WS/src/"
cd "$WS"
colcon build --event-handlers console_cohesion+
colcon test --event-handlers console_direct+
colcon test-result --verbose
set +u  # ROS setup scripts use unset variables
# shellcheck disable=SC1091
source install/setup.bash
set -u
cd "$REPO"

echo "== Benchmark: C++ then Python"
"$BIN/follower_bench"
python3 lesson-7/bench.py

echo "== The C++ follower drives a pretend robot (lesson-5/fake_robot.py) around a small square"
python3 lesson-5/fake_robot.py &
FAKE=$!
timeout -s INT 40 "$BIN/follow_waypoints" --ros-args \
  --params-file lesson-7/follower_cpp/config/params.yaml \
  -p 'waypoints:=[1.0, 0.0, 1.0, 1.0]' 2>&1 | tee /tmp/follower_cpp.log || true
kill "$FAKE" || true
grep -q "all waypoints done" /tmp/follower_cpp.log

echo "== Exercise starter still compiles; solution compiles and has the new max_turn parameter"
cp lesson-7/exercise/follow_waypoints.cpp "$WS/src/follower_cpp/src/follow_waypoints.cpp"
(cd "$WS" && colcon build --packages-select follower_cpp)
cp lesson-7/solution_try_first_before_opening/follow_waypoints.cpp "$WS/src/follower_cpp/src/follow_waypoints.cpp"
(cd "$WS" && colcon build --packages-select follower_cpp)
"$BIN/follow_waypoints" --ros-args -p max_turn:=0.5 &
NODE=$!
# WHY a retry loop: on a slow CI machine the node can take more than 5 s before ros2 can find it
for _ in 1 2 3 4 5 6; do
  sleep 5
  ros2 param get /follower max_turn | tee /tmp/max_turn.txt && break
done
kill "$NODE" || true
grep -q "0.5" /tmp/max_turn.txt

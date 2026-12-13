#!/usr/bin/env bash
# Lesson 8 checks in a ROS 2 Jazzy container: offline tests, a tiny training run, and the RL follower in real ROS.
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail

# WHY a venv with system site packages: Ubuntu 24.04 refuses `pip install` into the system Python,
# and --system-site-packages keeps rclpy visible inside the venv
python3 -m venv --system-site-packages /tmp/rlvenv
source /tmp/rlvenv/bin/activate
pip install --quiet torch --index-url https://download.pytorch.org/whl/cpu
pip install --quiet -r lesson-8/requirements.txt

cd lesson-8
echo "== Lesson 8: offline unit tests"
python3 -m unittest discover tests

echo "== Lesson 8: exercise starter fails, solution passes"
if python3 check_exercise.py; then echo "starter should not pass"; exit 1; fi
python3 check_exercise.py solution_try_first_before_opening/reward.py

echo "== Lesson 8: tiny training run (smoke test), save, load, compare"
python3 train.py --steps 2048 --envs 2 --out /tmp/smoke_model > /tmp/train.log
tail -n 2 /tmp/train.log
python3 compare.py --model /tmp/smoke_model.zip --runs 2

echo "== Lesson 8: the shipped model beats nothing, it must finish the square every time"
python3 compare.py --runs 20 | tee /tmp/compare.log
grep -q "RL (PPO) | 100%" /tmp/compare.log

echo "== Lesson 8: RL follower + pretend robot in real ROS (no Gazebo)"
python3 ../lesson-5/fake_robot.py &
FAKE=$!
timeout -s INT 90 python3 rl_follower.py --ros-args -p 'waypoints:=[1.0, 0.0, 1.0, 1.0]' 2>&1 | tee /tmp/rl_follower.log || true
kill "$FAKE" || true  # WHY plain kill: background jobs in a script ignore Ctrl+C
grep -q "all waypoints done" /tmp/rl_follower.log
ros2 launch rl_follow.launch.py --show-args

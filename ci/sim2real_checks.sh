#!/usr/bin/env bash
# Lesson 11 checks in a ROS 2 Jazzy container: randomised training environment, the driver node with the mock
# hardware in real ROS (watchdog, speed limit, odometry), and the Lesson 8 / 11 policies driving through it.
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail

python3 -m venv --system-site-packages /tmp/s2rvenv
source /tmp/s2rvenv/bin/activate
pip install --quiet torch --index-url https://download.pytorch.org/whl/cpu
pip install --quiet -r lesson-11/requirements.txt

cd lesson-11
echo "== Lesson 11: unit tests (physics, randomised env, driver maths, mock hardware, GPIO layer on mock pins)"
python3 -m unittest discover tests 2>&1 | tail -n 4

echo "== Lesson 11: exercise starter fails, solution passes"
if python3 check_exercise.py; then echo "starter should not pass"; exit 1; fi
python3 check_exercise.py solution_try_first_before_opening/randomise.py

echo "== Lesson 11: tiny randomised training run, then the before/after table with the shipped models"
python3 train_dr.py --steps 2048 --envs 2 --out /tmp/smoke_dr | tail -n 2
python3 compare_dr.py --after /tmp/smoke_dr.zip --robots 4 --episodes 1 > /dev/null
python3 compare_dr.py --robots 10 --episodes 3 | tee /tmp/compare_dr.log
grep -E "^\| L11 policy .* \| 100% in " /tmp/compare_dr.log  # the shipped policy must reach every goal on the perfect robot

echo "== Lesson 11: the driver node (mock hardware) in real ROS: moves, watchdog, NaN, speed limit"
python3 driver/robot_driver.py > /tmp/driver.log 2>&1 &
DRV=$!
status=0
timeout 60 python3 driver/check_driver.py || status=$?
cat /tmp/driver.log
kill "$DRV" || true  # WHY plain kill: background jobs in a script ignore Ctrl+C
[ "$status" -eq 0 ]

echo "== Lesson 11: the Lesson 5 PID follower drives the mock robot through the driver"
python3 driver/robot_driver.py > /tmp/driver2.log 2>&1 &
DRV=$!
timeout -s INT 90 python3 ../lesson-5/follow_waypoints.py --ros-args --params-file ../lesson-5/params.yaml \
  -p 'waypoints:=[1.0, 0.0, 1.0, 1.0]' 2>&1 | tee /tmp/pid_driver.log || true
kill "$DRV" || true
grep -q "all waypoints done" /tmp/pid_driver.log

echo "== Lesson 11: the randomised-training policy drives a 'realistic' imperfect mock robot"
python3 driver/robot_driver.py --ros-args -p mock_profile:=realistic > /tmp/driver3.log 2>&1 &
DRV=$!
timeout -s INT 120 python3 ../lesson-8/rl_follower.py --ros-args -p model:="$PWD/models/ppo_dr.zip" \
  -p 'waypoints:=[1.0, 0.0, 1.0, 1.0]' 2>&1 | tee /tmp/rl_driver.log || true
kill "$DRV" || true
cat /tmp/driver3.log
grep -q "all waypoints done" /tmp/rl_driver.log

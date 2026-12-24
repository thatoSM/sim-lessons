#!/usr/bin/env bash
# Lesson 15 in a ROS 2 Jazzy container: offline tests, then REAL headless Gazebo (software rendering for the
# lidar, no GPU) + Nav2, driven through commander.py. No API key, so only the rules are used.
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail

python3 -m venv --system-site-packages /tmp/voicevenv
source /tmp/voicevenv/bin/activate
pip install --quiet -r lesson-15/requirements.txt

echo "== Lesson 15: offline tests"
(cd lesson-15 && python3 -m unittest discover tests)

echo "== Lesson 15: exercise starter fails, solution passes"
if python3 lesson-15/check_exercise.py; then echo "starter should not pass"; exit 1; fi
(cd lesson-15 && python3 check_exercise.py solution_try_first_before_opening)
if python3 lesson-15/commander.py --dry-run </dev/null; then echo "must refuse to start without a stop rule"; exit 1; fi

echo "== Lesson 15: headless Gazebo + Nav2"
ros2 launch lesson-15/sim.launch.py gui:=false > /tmp/sim.log 2>&1 &
SIM=$!
python3 -u lesson-15/commander.py --solution --no-ai --listen </dev/null > /tmp/commander.log 2>&1 &
CMD=$!
status=0
timeout 600 python3 -u lesson-15/tests/gazebo_e2e.py || status=$?
if [ "$status" -ne 0 ]; then
  echo "--- commander"; tail -n 40 /tmp/commander.log
  echo "--- simulator"; grep -iE "error|warn" /tmp/sim.log | head -n 40; tail -n 60 /tmp/sim.log
fi
kill "$CMD" "$SIM" || true
pkill -f nav2 || true
pkill -f "gz sim" || true
exit "$status"

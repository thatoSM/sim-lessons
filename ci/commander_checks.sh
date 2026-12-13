#!/usr/bin/env bash
# Lesson 10 checks in a ROS 2 Jazzy container: unit tests, the allow-list from the command line, and the
# commander driving a pretend robot through the whole Nav2 stack (no Gazebo, no network, no API key).
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail

python3 -m venv --system-site-packages /tmp/cmdvenv
source /tmp/cmdvenv/bin/activate
pip install --quiet -r lesson-10/requirements.txt

cd lesson-10
echo "== Lesson 10: unit tests (allow-list, mock planner, fake Gemini client, places on the map)"
python3 -m unittest discover tests 2>&1 | tail -n 5

echo "== Lesson 10: exercise starter fails, solution passes"
if python3 check_exercise.py; then echo "starter should not pass"; exit 1; fi
python3 check_exercise.py solution_try_first_before_opening/wait_action.py

echo "== Lesson 10: commander without ROS: a safe command is accepted, unsafe ones are rejected (exit 2)"
python3 commander.py --mock --dry-run --once "go to the kitchen and then rotate left 90 degrees"
for bad in "delete all files" "go to mars" "spin 5000 degrees" "rotate 90 degrees at speed 9"; do
  status=0
  python3 commander.py --mock --dry-run --once "$bad" || status=$?
  [ "$status" -eq 2 ] || { echo "expected rejection (exit 2) for: $bad, got $status"; exit 1; }
done

cd ..
echo "== Lesson 10: Nav2 + pretend robot (no Gazebo): the commander drives it"
ros2 launch lesson-6/nav_fake.launch.py > /tmp/nav_fake.log 2>&1 &
NAV=$!
cd lesson-10
status=0
timeout 300 python3 commander.py --mock --once "go to the kitchen and then rotate left 90 degrees and then come home" || status=$?
if [ "$status" -eq 0 ]; then
  echo "== Lesson 10: a rejected command with the real robot attached does not move it"
  timeout 120 python3 commander.py --mock --once "go to mars" || status=$?
  [ "$status" -eq 2 ] && status=0 || status=1
fi
if [ "$status" -ne 0 ]; then tail -n 80 /tmp/nav_fake.log; fi
kill "$NAV" || true
pkill -f nav2 || true
exit "$status"

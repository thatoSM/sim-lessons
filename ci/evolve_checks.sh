#!/usr/bin/env bash
# Lesson 12 checks in a ROS 2 Jazzy container: offline tests, the exercise, a mocked evolution run, the real
# OpenEvolve tool against a fake local model, the ROS scorer on the pretend robot, and (best effort) headless Gazebo.
# No real language model, no GPU, no network beyond pip.
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

python3 -m venv --system-site-packages /tmp/evvenv
source /tmp/evvenv/bin/activate
pip install --quiet -r lesson-12/openevolve_run/requirements.txt

cd lesson-12
echo "== Lesson 12: unit tests"
python3 -m unittest discover tests 2>&1 | tail -n 5

echo "== Lesson 12: exercise starter fails, solution passes"
if python3 check_exercise.py; then echo "starter should not pass"; exit 1; fi
python3 check_exercise.py solution_try_first_before_opening/fitness.py

echo "== Lesson 12: evolve.py with the mock model (no Ollama): the score must go up"
python3 evolve.py --llm mock --iterations 8 --pause 0 --out /tmp/evolve_out | tee /tmp/evolve.log
grep -q "reached the iteration cap (8)" /tmp/evolve.log
python3 - <<'PY'
import re
m = re.search(r"score ([0-9.]+) -> ([0-9.]+)", open('/tmp/evolve.log').read())
assert float(m.group(2)) > float(m.group(1)), m.group(0)
PY

echo "== Lesson 12: the real OpenEvolve tool, with a fake local model server"
python3 - <<'PY' &
import sys, time
sys.path.insert(0, 'tests')
from fake_ollama import FakeOllama
s = FakeOllama()
open('/tmp/fake_url', 'w').write(s.url)
s.thread.start()
time.sleep(300)
PY
FAKE_LLM=$!
until [ -s /tmp/fake_url ]; do sleep 0.5; done
sed "s#http://localhost:11434/v1#$(cat /tmp/fake_url)/v1#" openevolve_run/config.yaml > /tmp/oe.yaml
python3 capped_run.py --minutes 5 -- openevolve-run follower.py openevolve_run/evaluator.py \
  --config /tmp/oe.yaml --iterations 3 --output /tmp/oe_out 2>&1 | tail -n 12 | tee /tmp/oe.log
kill "$FAKE_LLM" || true
python3 - <<'PY'
import json
info = json.load(open('/tmp/oe_out/best/best_program_info.json'))
assert info['metrics']['combined_score'] > 86.6, info['metrics']
print('OpenEvolve best combined_score:', info['metrics']['combined_score'])
PY

echo "== Lesson 12: ROS scorer with the pretend ROS robot (no Gazebo)"
python3 ../lesson-5/fake_robot.py &
FAKE=$!
python3 score.py follower.py --backend ros --route short --wall-limit 90 | tee /tmp/score_ros.json
kill "$FAKE" || true  # WHY plain kill: background jobs in a script ignore Ctrl+C
python3 - <<'PY'
import json
r = json.loads(open('/tmp/score_ros.json').read().strip().splitlines()[-1])
assert r['reached'] == 2 and r['score'] > 60, r
PY
echo "== Lesson 12: no simulator running gives a clear error, not a hang"
python3 score.py follower.py --backend ros --wall-limit 5 | grep -q "no /odom received"

echo "== Lesson 12: launch file accepts headless:=true"
cd ..
ros2 launch lesson-4/sim.launch.py --show-args | grep -q headless

echo "== Lesson 12: headless Gazebo (server only) scored through ROS"
status=0
ros2 launch lesson-4/sim.launch.py headless:=true > /tmp/gz_headless.log 2>&1 &
GZ=$!
cd lesson-12
timeout 150 bash -c 'until ros2 topic list 2>/dev/null | grep -q "^/odom$"; do sleep 2; done' || status=1
if [ "$status" -eq 0 ]; then
  python3 score.py follower.py --backend ros --route short --wall-limit 150 | tee /tmp/score_gz.json || status=1
  python3 - <<'PY' || status=1
import json
r = json.loads(open('/tmp/score_gz.json').read().strip().splitlines()[-1])
print(r)
assert r['reached'] == 2, r
PY
fi
if [ "$status" -ne 0 ]; then tail -n 60 /tmp/gz_headless.log; fi
kill "$GZ" || true
pkill -f "gz sim" || true
exit "$status"

#!/usr/bin/env bash
# Lesson 9 checks in a ROS 2 Jazzy container: unit tests, camera robot files, and the detector node
# running in real ROS against a pretend camera (no Gazebo, no GPU, no downloads).
# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash  # WHY before `set -u`: ROS setup scripts use unset variables
set -euo pipefail

# WHY system site packages: python3-opencv (apt) matches ROS's numpy; pip only adds onnxruntime and onnx
python3 -m venv --system-site-packages /tmp/detvenv
source /tmp/detvenv/bin/activate
pip install --quiet -r lesson-9/requirements.txt
python3 -c "import cv2, numpy; print('opencv', cv2.__version__, 'numpy', numpy.__version__)"

echo "== Lesson 9: robot with camera"
xmllint --noout lesson-9/robot.urdf
check_urdf lesson-9/robot.urdf
gz sdf -p lesson-9/robot.urdf | tee /tmp/robot9.sdf
grep -q "type='camera'" /tmp/robot9.sdf
grep -q "<gz_frame_id>camera_link</gz_frame_id>" /tmp/robot9.sdf
grep -q "<topic>/camera/image_raw</topic>" /tmp/robot9.sdf
ros2 launch lesson-9/camera.launch.py --show-args

cd lesson-9
echo "== Lesson 9: offline unit tests"
python3 -m unittest discover tests

echo "== Lesson 9: exercise starter fails, solution passes"
if python3 check_exercise.py; then echo "starter should not pass"; exit 1; fi
python3 check_exercise.py solution_try_first_before_opening/safety.py

echo "== Lesson 9: a freshly built dummy model works with try_image.py"
python3 make_dummy_model.py
python3 -c "import cv2, numpy as np; cv2.imwrite('/tmp/grey.jpg', np.full((480, 640, 3), 90, np.uint8))"
python3 try_image.py /tmp/grey.jpg | tee /tmp/try.log
grep -q "taxi" /tmp/try.log

echo "== Lesson 9: detector node + pretend camera in real ROS"
python3 fake_camera.py &
CAM=$!
python3 detector_node.py > /tmp/detector.log 2>&1 &
DET=$!
status=0
timeout 60 python3 check_detections.py || status=$?
cat /tmp/detector.log
kill "$DET" "$CAM" || true  # WHY plain kill: background jobs in a script ignore Ctrl+C
[ "$status" -eq 0 ]

echo "== Lesson 9: swapping the model and the class names is only a parameter change"
printf 'pedestrian\nbakkie\n' > /tmp/other.names
cp models/dummy.onnx /tmp/other_model.onnx
python3 fake_camera.py &
CAM=$!
python3 detector_node.py --ros-args -p model:=/tmp/other_model.onnx -p names:=/tmp/other.names > /tmp/detector2.log 2>&1 &
DET=$!
status=0
timeout 60 python3 check_detections.py | tee /tmp/check2.log || status=$?
kill "$DET" "$CAM" || true
[ "$status" -eq 0 ]
grep -q '"pedestrian"' /tmp/check2.log

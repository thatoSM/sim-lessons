# Lesson 9: Give the robot eyes: an object detector on the camera

By the end you will have a camera on the simulated robot, a ROS 2 node that runs an ONNX object-detection model on every picture, and two new topics: the detections and a picture with boxes drawn on it. The node is built so that **your own road-scene model** (the `road-scene-detector` repo) drops in later by changing two parameters.
Time: about 2 hours. Cost: free. You need Lesson 6 finished (this uses its room). **No GPU is needed**; it runs on the CPU.

> **Honest note:** CI tests the detector code, the decoding of both YOLO output layouts, and the whole node against a *pretend* camera and a *dummy* model on real ROS 2 Jazzy. Not tested anywhere yet: the Gazebo camera, the real YOLO download and export, and real detections. See "Common problems". Also: **a COCO model will not recognise Gazebo's plain brown boxes.** To see real detections use a photo (Part 5).

## Part 1: The ideas

- **Camera sensor**: Gazebo renders what the camera would see and publishes it as a picture (`gz.msgs.Image`). `ros_gz_bridge` turns it into a ROS `sensor_msgs/Image` on `/camera/image_raw`.
- **Object detector (YOLO)**: a neural network that takes a picture and returns boxes: where, which class, how sure (score).
- **ONNX**: a file format for a trained network that does not depend on the training library. **onnxruntime** runs it fast on the CPU (or the GPU later). Same format your Kaggle notebook exports.
- **Letterbox**: YOLO wants a square 640 x 640 input. We shrink the picture to fit, and pad the rest with grey, so nothing gets squashed. After detection we undo the shrink and padding to get boxes in the original picture's pixels.
- **NMS** (non-maximum suppression): old-style YOLO outputs thousands of overlapping candidate boxes; NMS keeps the best one per object. New YOLO26 models do this inside the network ("end-to-end"), and our decoder handles **both** layouts by looking at the output shape.
- **`vision_msgs/Detection2DArray`**: the standard ROS message for boxes, so other nodes (a safety node, a tracker) can use detections without knowing about YOLO.

## Part 2: Read the code

1. `detector.py`: no ROS. `letterbox`, `decode`, `nms`, `to_original`, `draw` and the `Detector` class that wraps onnxruntime. Start with the `Detector.detect` method; it is 6 lines.
2. `detector_node.py`: the plumbing. Image in, `Detector`, `Detection2DArray` and an annotated image out. Parameters: `model`, `names`, `conf`, `use_gpu`, `image_topic`.
3. `robot.urdf`: Lesson 6's robot plus a `camera_link` and a `camera` sensor (640 x 480, 10 pictures a second, 60 degree field of view).
4. `camera.launch.py`: the Lesson 6 room, the robot, the bridge (now with the camera image) and the detector.
5. `fake_camera.py`: a pretend camera, so you can test everything without Gazebo.
6. `make_dummy_model.py`: builds a tiny fake ONNX "detector" that always reports one box in the middle. For tests and a first try.

## Part 3: Install (once)

```bash
sudo apt install -y python3-venv python3-pip python3-opencv ros-jazzy-vision-msgs
python3 -m venv --system-site-packages ~/venv-det
source ~/venv-det/bin/activate
pip install -r ~/sim-lessons/lesson-9/requirements.txt
```

Expected: a minute of downloading. `python3-opencv` comes from Ubuntu (not pip) because it matches the numpy version ROS uses. Every new terminal needs `source ~/venv-det/bin/activate`.

(If you already made `~/venv-rl` in Lesson 8 you can use that one: `pip install -r requirements.txt` in it.)

## Part 4: Try it with the dummy model, no Gazebo

```bash
cd ~/sim-lessons && git pull
cd lesson-9
python3 -m unittest discover tests
python3 make_dummy_model.py
python3 try_image.py some_photo.jpg
```

Expected: `Ran 9 tests ... OK`; `wrote .../models/dummy.onnx`; then `running on CPUExecutionProvider`, `1 detections in 8 ms` and a line `taxi 0.90 box (...)`. It also writes `some_photo_detected.jpg`: open it and find the green box. (Any picture works; the dummy always says "taxi" in the middle.)

Now in ROS. Three terminals, each with the venv activated:

```bash
python3 fake_camera.py                       # terminal 1
python3 detector_node.py                     # terminal 2
python3 check_detections.py                  # terminal 3
```

Expected in terminal 2: `model .../dummy.onnx (6 class names), running on CPUExecutionProvider` and every 3 seconds `10.0 frames/s, 1 detections in the last frame`. Terminal 3: `OK: got "taxi" score 0.90 ...`. Also try:

```bash
ros2 topic echo /detections --once
ros2 topic hz /detections/image
```

To **see** the annotated picture: `ros2 run rqt_image_view rqt_image_view` (install with `sudo apt install ros-jazzy-rqt-image-view`) and choose `/detections/image`.

## Part 5: A real YOLO model

Export a small pretrained model once (downloads about 6 MB of weights):

```bash
pip install ultralytics
python3 export_yolo.py
```

Expected: a long log, then `wrote .../models/yolo26n.onnx`. **Licence:** Ultralytics YOLO is AGPL-3.0. That is fine for learning and a personal portfolio, but if you ever ship a product built on it you must publish your source or buy their enterprise licence. This is why the weights are not in the repo.

Try it on a photo with people or cars in it (a street photo from your own phone is perfect):

```bash
python3 try_image.py street.jpg --model models/yolo26n.onnx --names coco.names
```

Expected: lines like `person 0.87 box (...)` and `street_detected.jpg` with green boxes. Then through ROS, with your photo as the "camera":

```bash
python3 fake_camera.py --ros-args -p file:=street.jpg
python3 detector_node.py --ros-args -p model:=models/yolo26n.onnx -p names:=coco.names
```

On a Ryzen 5 3600 expect roughly 10 to 20 frames per second with `yolo26n` on the CPU (a guess: check the `frames/s` log line on your PC).

### Plugging in your own model later

When your Kaggle training finishes, you get `best.onnx` (the notebook exports it with the same call as `export_yolo.py`). The class names must be in the **same order as training**: `road_scene.names` here is a copy of `roadscene/classes.py` from the road-scene-detector repo (taxi, bakkie, pedestrian, pothole, robot, donkey_cart). No code changes:

```bash
python3 detector_node.py --ros-args -p model:=/path/to/best.onnx -p names:=road_scene.names
```

Pass `-p use_gpu:=true` after `pip install onnxruntime-gpu` (needs CUDA 12 and cuDNN in WSL; the node prints which provider it really uses, and falls back to the CPU if CUDA is missing).

## Part 6: In Gazebo

```bash
ros2 launch camera.launch.py
```

Expected: Gazebo opens the Lesson 6 room with the robot (now with a small black camera box at the front). After 15 seconds the detector starts. Check:

```bash
ros2 topic hz /camera/image_raw
```

Expected: about `average rate: 10.0`. View `/camera/image_raw` in `rqt_image_view`. Drive the robot (`ros2 run teleop_twist_keyboard teleop_twist_keyboard` or `ros2 topic pub`, see Lesson 4) and watch the picture change. With the dummy model, `/detections/image` shows a green "taxi" box in the middle of every picture; with a COCO model it shows nothing (plain boxes are not objects it knows). To get real detections in Gazebo, add a person or car model from the Gazebo Fuel library (in Gazebo's **Resource Spawner** panel, search for "pedestrian" or "car"), and drive up to it.

With a model: `ros2 launch camera.launch.py model:=$HOME/sim-lessons/lesson-9/models/yolo26n.onnx names:=$HOME/sim-lessons/lesson-9/coco.names`.

## Common problems

1. **`ModuleNotFoundError: onnxruntime` / `cv2` / `vision_msgs`**: venv not active, or step Part 3 incomplete. `vision_msgs` comes from `ros-jazzy-vision-msgs`.
2. **No `/camera/image_raw` in Gazebo**: the Sensors system needs a working graphics engine. In Lesson 6 you tested the lidar; if that worked, the camera will. Otherwise see the `ogre2` / `ogre` note in Lesson 6.
3. **`unsupported image encoding`**: the node reads `rgb8`, `bgr8`, `mono8`. Gazebo's `R8G8B8` becomes `rgb8`.
4. **All detections are in the wrong place or class**: wrong names file (order must match training), or the model was exported with different settings. Run `try_image.py` on a photo first; it prints `running on ...` and the boxes.
5. **Low frame rate**: raise `conf`, use `yolo26n` instead of `s`, or close other programs. The node drops old frames instead of queueing them, so it stays real-time (but skips pictures).

## What next

Lesson 10: a language model that turns "go to the kitchen" into robot actions, with a safety allow-list.

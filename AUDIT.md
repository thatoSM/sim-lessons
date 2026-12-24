# Audit of lessons 0 to 3

Checked every command, file path, script name, topic, message type and expected output in `LESSON_N.md` and `EXERCISE.md` against the repo files and the official ROS 2 Jazzy / Gazebo Harmonic docs. Nothing here was run on a real Windows, Ubuntu or ROS 2 machine.

## Checked and OK

- **README table:** all four lesson links point at files that exist.
- **Lesson 0:** `setup.ps1` does what Part 2 says (30 GB check, admin check, `wsl --install -d Ubuntu-24.04`). `install_ros2.sh` steps `[1/6]` to `[6/6]` match Part 4. Package names `ros-jazzy-desktop`, `ros-jazzy-ros-gz` (Gazebo Harmonic) and `ros-dev-tools` match the docs. Test commands `ros2 run demo_nodes_cpp talker/listener`, `gz sim -v4 shapes.sdf`, and `ros2 launch ros_gz_sim gz_sim.launch.py gz_args:="shapes.sdf"` are valid.
- **Lesson 1:** `talker.py`, `listener.py`, `exercise/shouter.py` and the solution exist at the paths used. Topic `chatter`, node names `talker`/`listener`/`shouter`, `std_msgs/String`, `/shout` all match the text. The five "important lines" are in `talker.py`.
- **Lesson 2:** `drive.py`, `exercise/stopper.py` and the solution exist. Topics `/turtle1/cmd_vel` and `/turtle1/pose`, types `geometry_msgs/msg/Twist` and `turtlesim/msg/Pose`, `turtlesim_node`, `turtle_teleop_key`, the `/reset` service and the spawn message (`5.544445`) match Jazzy turtlesim. `MARGIN`, `linear.x = 1.0` and the log format `[driver]: x= y= heading=` are in `drive.py`.
- **Lesson 3:** `demo.launch.py`, `drive_param.py`, `params.yaml`, `exercise/exercise.launch.py` and the solution exist. YAML node name `driver` equals the node name in `drive_param.py`; parameters `speed` and `margin` match. `ros2 launch <path>` to a launch file works; `__file__` is defined for path-loaded launch files. `ros2 param get/set` output strings match.
- **CI:** ShellCheck, PSScriptAnalyzer, ruff and compileall cover every script in the lessons.

## Changed

- `install_ros2.sh`: finds the latest `ros-apt-source` version via the `/releases/latest` redirect (as the current Jazzy docs do) instead of the rate-limited GitHub API; stops with a clear message on an empty version, a failed download, or missing `noble-updates` apt source.
- `LESSON_0.md`: Part 2 said the `setup.ps1` output ends with the "RESTART NOW" line; the script prints more lines after it. Text now matches.

## Needs PC testing

- `setup.ps1` on real Windows 10/11 (the `wsl --list --quiet` check, the admin check, `wsl --install` behaviour, whether a restart is requested before or after Ubuntu first starts).
- `install_ros2.sh` on a fresh Ubuntu 24.04 in WSL: the apt source download, the long install, `rosdep init`.
- The `cp /mnt/c/Users/<your Windows name>/<your sim-lessons folder>/...` step in Part 4: depends on the Windows user name and where the repo was cloned or unzipped.
- Gazebo and turtlesim windows through WSLg, and Gazebo with the GTX 1660 SUPER.
- All Python scripts and launch files against a real ROS 2 Jazzy: runtime behaviour such as the turtle escaping the wall margin, `ros2 launch demo.launch.py` from a plain file path, and `-p speed:=3.0` reaching the node in the exercise.
- Exact log timestamps and `ros2 topic echo` formatting shown in "Expected" blocks.

# Audit of lessons 4 to 7

Names were checked against the official sources, not memory: `ros_gz` (jazzy branch: `ros_gz_sim create` arguments, `parameter_bridge` syntax and message table), `gz-sim` 8 (the `DiffDrive` system and its settings, the `diff_drive.sdf` example), `navigation2` (jazzy: `bringup_launch.py` arguments, stock `nav2_params.yaml`, `rviz_launch.py`, `nav2_simple_commander.BasicNavigator`). Everything was then run in CI inside a real `ros:jazzy` container, **without a GPU, Gazebo window or physics simulation**.

## What CI proves (and where)

- **Lesson 4:** `check_urdf` accepts `robot.urdf`; `gz sdf -k` accepts `world.sdf`; `gz sdf -p` converts the URDF and keeps the `DiffDrive` plugin, wheel joints and caster friction (read in the CI log); `create`, `parameter_bridge` and `robot_state_publisher` exist; `sim.launch.py` loads; `read_odom.py` and both `square.py` files start under real rclpy.
- **Lesson 5:** `pid.py` and `controller.py` unit tests (9, no ROS); the exercise solution passes `check_exercise.py`, the starter does not; `follow_waypoints.py` plus `fake_robot.py` run under real ROS 2 and the follower logs "all waypoints done".
- **Lesson 6:** `world.sdf` and the map are regenerated from `make_world.py` and compared; `gz sdf` accepts the world and the URDF with `gpu_lidar` and `gz_frame_id`; `nav.launch.py` loads. The **whole Nav2 stack** (map server, AMCL, planner, MPPI controller, collision monitor, behavior tree) runs against `fake_world.py`, `nav_goal.py` reaches (3, 2), and the exercise solution patrols three spots and returns home.
- **Lesson 7:** real `colcon build` and `colcon test` (7 gtest cases), both benchmarks, the C++ node against `fake_robot.py`, and the exercise starter and solution both compile (the solution is checked with `ros2 param get /follower max_turn`).

## Bugs found by those checks and fixed before merge

- CI-only: ROS setup scripts fail under `set -u` (fixed in `ci/*.sh`).
- Lesson 6: `BasicNavigator.waitUntilNav2Active()` re-sends a default initial pose of (0, 0) until AMCL answers. That moved the robot's position on the map and made the patrol fail. `nav_goal.py` now has `wait_for_nav2()` which avoids it.
- Lesson 5: the first line-following gains looped the robot in a circle in the offline test; retuned (`kp=1.0, kd=3.0`).

## Needs PC testing

Things CI cannot show. Please try these on your Windows + WSL machine, and report the first error text:

1. **Gazebo window under WSLg with the GTX 1660 SUPER** for Lessons 4 and 6: the 3D scene appears, no black window, reasonable speed.
2. **Lesson 4:** the robot really drives in a circle with the `ros2 topic pub` command; wheels turn the right way; `/odom` values roughly match what you see; the caster really slides (friction 0.001); `ros2 run tf2_tools view_frames` shows `odom -> base_footprint -> base_link`; keeping the last `cmd_vel` until you send a stop (DiffDrive behaviour described in the lesson).
3. **Lesson 5:** the follower in Gazebo (gains were tuned on a perfect pretend robot, wheel slip may need `kp`/`kd` changes); `ros2 launch follow.launch.py` timing (15 s delay may need to be longer on your PC).
4. **Lesson 6, most likely to need tweaks:** the Gazebo `gpu_lidar` with the `ogre2` render engine in WSL (fallbacks are in the lesson); `/scan` arriving and frame `lidar_link`; AMCL settling at the spawn pose (-3, -2); RViz opening and showing the map, particles and path; goals in RViz; `nav_goal.py` and the patrol on the Gazebo robot (Nav2 stock limits, 0.5 m/s, are used); CPU load of Gazebo + Nav2 + RViz together.
5. **Lesson 7:** `colcon build` in your own `~/ros2_ws` (symlink path, build time and RAM), running `follow.launch.py` against Gazebo, and your own benchmark numbers (CI measured 0.084 us C++ vs 0.93 us Python).
6. **RViz and `ros2 action send_goal` commands** typed exactly as in Lesson 6 Part 4.


# Audit of lessons 8 to 10

## Lesson 8 (reinforcement learning)

Names checked against the Stable-Baselines3 and Gymnasium sources and docs (`PPO`, `make_vec_env`, `PPO.load(custom_objects=...)`, `check_env`). Everything ran in the new CI job `rl` inside a real `ros:jazzy` container on CPU: 7 unit tests (including Gymnasium's `check_env`), exercise starter fails and solution passes (it trains 60 000 steps with the learner's reward), a 2048-step smoke training with save, load and compare, the shipped model finishing the square in 20 of 20 runs, and `rl_follower.py` plus `lesson-5/fake_robot.py` in real ROS until "all waypoints done".

Bug found by CI: a model saved on one machine would not load on Ubuntu 24.04 (pickled numpy arrays from numpy 2 against numpy 1.26). `load_model` now replaces those pickled objects and `train.py` leaves them out when saving.

### Needs PC testing (L8)

- The venv install on your WSL (`python3 -m venv --system-site-packages`, CPU PyTorch wheel, download time).
- Training time on your Ryzen 5 3600 (about 25 s on a cloud CPU for 150 000 steps).
- `rl_follower.py` against the Gazebo robot: the policy was trained on a perfect pretend robot, so wheel slip may hurt it; the lesson says how to add noise.
- Your own numbers in the `compare.py` table (the one in the lesson came from a cloud CPU).

## Lesson 9 (camera and ONNX detector)

Names checked against the `ros_gz` jazzy README (bridge syntax `sensor_msgs/msg/Image[gz.msgs.Image`) and the `vision_msgs` ros2 branch source (`Detection2D`, `BoundingBox2D.center.position`, `ObjectHypothesisWithPose.hypothesis.class_id/score`). The Ultralytics docs say the end-to-end export (YOLO26) has rows of `[x1, y1, x2, y2, confidence, class_id]`; the decoder picks the layout from the output shape, so the row count (300 or 1000) does not matter.

CI job `detector` (real `ros:jazzy` container, CPU, no downloads): `check_urdf` and `gz sdf -p` accept the camera robot (camera sensor, topic and frame id present in the converted SDF); the launch file loads; 9 unit tests (letterbox maths, both output layouts, NMS, box mapping back to picture pixels, onnxruntime on a generated dummy ONNX model, names files); exercise starter fails and solution passes; `try_image.py`; `detector_node.py` + `fake_camera.py` in real ROS publish `Detection2DArray` and an annotated image (`check_detections.py`); swapping model path and names file is only a parameter change.

### Needs PC testing (L9)

- The Gazebo `camera` sensor under WSLg (same `ogre2` question as the Lesson 6 lidar), `/camera/image_raw` at 10 Hz, the field of view and mounting height.
- `export_yolo.py` with the real `ultralytics` package and a real `yolo26n` download, and that the output really is the end-to-end layout (`try_image.py` prints boxes, so a wrong layout shows up at once).
- Real detections on a street photo, and the frame rate on your Ryzen 5 3600.
- `use_gpu:=true` with `onnxruntime-gpu` under WSL (CUDA 12 + cuDNN). Not needed for the lesson.
- Your own `best.onnx` from road-scene-detector with `road_scene.names` (order must match `roadscene/classes.py`).
- `rqt_image_view` showing `/detections/image`.

## Lesson 10 (language to actions, safety allow-list)

`google-genai` names were checked by building the real objects offline with the installed package (`FunctionDeclaration`, `Schema` with `enum`, `minimum`, `maximum`, `min_items`, `GenerateContentConfig(automatic_function_calling=AutomaticFunctionCallingConfig(disable=True))`, `response.function_calls`); the same call style as the Jarvis project's `brain.py`. The Gemini call itself needs a key and the network, so it was never made.

CI job `commander` (real `ros:jazzy` container, mock planner, no key, no network): 27 unit tests (every unsafe case: unknown action, unknown place, out-of-range, wrong types incl. `True` and `NaN`, extra or missing parameters, too many steps, a plan with one bad step is dropped whole, a hallucinated function from a fake Gemini client, a text-only answer, no `subprocess`/`eval`/`exec` in the lesson, every place on free floor of the Lesson 6 map); exercise starter fails and solution passes; the commander rejects unsafe commands with exit code 2; and the commander drives the pretend robot through the full Nav2 stack (go to kitchen, rotate, come home) while a rejected command does not move it.

Also fixed: a timing race in the Lesson 7 CI script (`ros2 param get` ran 5 s after starting the node and failed once with "Node not found"); it now retries.

### Needs PC testing (L10)

- A real Gemini call with your key: that the model really answers with function calls for your sentences (`python3 commander.py --dry-run`), and the free-tier rate limits. The default model name `gemini-2.5-flash` may change.
- The commander against Gazebo and RViz: `rotate` (cmd_vel for angle / speed seconds, open loop, so the angle is only approximate on a real robot), `go_to` for all five places, and the `--confirm` prompt.
- The `.env` handling in WSL (file in `lesson-10`, no stray spaces).

## Lesson 11 (sim-to-real prep)

Names checked: `gpiozero` 2.x signatures read from the installed package (`Motor(forward, backward, *, enable, pwm)`, `DigitalInputDevice(pin, *, pull_up)`, `when_activated`) and exercised against gpiozero's own mock pins (`MockFactory(pin_class=MockPWMPin)`); message types `nav_msgs/Odometry`, `geometry_msgs/Twist` and `tf2_ros.TransformBroadcaster`.

CI job `sim2real` (real `ros:jazzy` container, CPU): 26 unit tests (physics ranges and seeding, the randomised Gymnasium env incl. `check_env`, latency and slip really slow the robot, noise affects only observations, odometry maths, watchdog, NaN/limit clamping, mock hardware with a fake clock, the GPIO layer on mock pins incl. pin file validity); the exercise starter fails and the solution passes; a 2048-step randomised training run and the before/after table with the shipped models; `robot_driver.py` in real ROS 2 against `check_driver.py` (moves, 50 Hz odom, watchdog stop, NaN ignored, speed clamp); the Lesson 5 PID follower and the Lesson 8 `rl_follower.py` with the randomised-training model both finish a small square through the driver (the RL one on the "realistic" imperfect mock robot).

Honest results (see LESSON_11.md Parts 3 and 4): domain randomisation did **not** measurably improve the Lesson 8 policy on the goal-reaching task; and on one fixed "realistic" mock robot (left motor 34% weaker, 0.15 m wheel base) both RL policies orbit the first waypoint while the PID follower arrives (found by running the chain in a plain-Python emulation; not part of CI, which uses the milder profile).

Parts list: prices read from retailer pages on 13 Dec 2026 (Communica, PiShop, RS, COMX), each with its link; items the lookup could not read are marked "Not checked" with a guess range. Nothing bought.

### Needs PC testing (L11)

- Re-run `train_dr.py` and `compare_dr.py` on your PC; your table will differ a little (random seeds).
- `GpioHardware` on a real Raspberry Pi with an L298N, motors and LM393 slot sensors: pin wiring, PWM frequency and motor whine, `min_duty`, encoder bounce (add `bounce_time` to `DigitalInputDevice` if ticks double count), direction taken from the last command, `python3-lgpio` on a Pi 5.
- Ubuntu Server 24.04 + `ros-jazzy-ros-base` on the Pi; the driver over Wi-Fi with your PC (same `ROS_DOMAIN_ID`); real wheel radius, separation, `ticks_per_rev` and `max_wheel_speed` in `params_pi.yaml`.
- Whether the real car matches the `Physics` ranges (Part 5 of the lesson says how to measure), and the policy on the real floor (start with `max_linear` 0.15 and a hand on the power switch).
- Current prices before buying anything: they move, and the "Not checked" lines are guesses.

## Lesson 12 (evolve the follower with a local model)

Names checked: `openevolve==0.4.1` installed from PyPI and run for real (`openevolve-run <program> <evaluator> --config ... --iterations N --output ...`); config keys read from its `config.py` and loaded with `openevolve.config.load_config` (`llm.api_base`, `llm.primary_model`, `diff_based_evolution`, `enforce_evolve_blocks`, `evaluator.timeout`, `max_iterations`). Ollama's `/api/chat` body (`keep_alive`, `options.num_ctx`, `stream`) written from Ollama's documented API; the docs host is not reachable from the cloud, so the exact field names were **not** re-read this session.

CI job `evolve` (real `ros:jazzy` container, CPU, no model, no network except pip): unit tests (scorer ignores a controller's own "reached" claim; speed and NaN clamping; the code checks reject imports, `open`, `eval`, `__class__`, syntax errors, over-long code; iteration and time caps, hard maximums; GPU temperature wait, give-up and no-`nvidia-smi` paths with fake readings; a hung candidate is killed and scores 0; request shape sent to a fake Ollama server); exercise starter fails and solution passes; `evolve.py --llm mock` raises the score; the **real OpenEvolve** run against a fake model server records an improvement and is stopped by `capped_run.py` rules; `score.py --backend ros` against Lesson 5's pretend ROS robot; and a best-effort headless Gazebo run (`sim.launch.py headless:=true`, scored through ROS).

Also changed: `lesson-4/sim.launch.py` got a `headless` launch argument (default `false`, so Lesson 4 behaves as before).

### Needs PC testing (L12)

- **The real model.** Nobody has run `llama3.2:3b` in this loop: how many answers are rejected, whether any beats the start, how long one iteration takes on the GTX 1660 SUPER, and the VRAM it uses.
- `nvidia-smi` inside WSL2 (temperature reading and the 80 C pause), and `keep_alive` really unloading the model after 60 s (`ollama ps`).
- WSL reaching Ollama on Windows with `networkingMode=mirrored`; the Windows `py evolve.py --backend plain` route.
- Gazebo headless on the real PC (`headless:=true`), run time per scoring run, and whether the pretend-robot winner holds up there.
- `openevolve-run` with the real model: the prompt format a 3B model follows, and whether `enforce_evolve_blocks` copes with its answers.

## Lesson 13 (SmolVLA explainer)

An explainer plus a toy; SmolVLA itself was **not run** (Hugging Face is blocked from the cloud, and the download is probably over the 500 MB rule). Facts about SmolVLA (450M parameters, `lerobot/smolvla_base`, "CPU or one consumer GPU" claim, 4 hours on an A100 for the documented fine-tune, SO-100/SO-101 arms, the changed LeRobot command names) were read from the Hugging Face blog source on GitHub, the arXiv abstract and LeRobot's `smolvla.mdx`; no memory requirement is published. CI (job `python`): 8 unit tests of the toy (chunk length and limits, empty answer for an unknown sentence, async faster than sync, NaN/text/huge values clamped, no request while one is in flight), the exercise starter fails and the solution passes.

### Needs PC testing (L13)

- Nothing is installed or downloaded by this lesson. If you try the real model (see `BACKLOG.md`): the real file size, VRAM and CPU speed, and whether the LeRobot command names still match.

## Lesson 14 (Wokwi and microcontroller basics)

Facts read: Wokwi's free plan (unlimited simulations, public projects, virtual Wi-Fi) and its supported boards (Uno, Mega, ESP32, STM32, ATtiny85, Pi Pico) from wokwi.com/pricing and docs.wokwi.com. **Not confirmed:** the part type names and pin names in `wokwi/diagram.json` (`wokwi-arduino-uno`, `wokwi-led`, `wokwi-resistor`, `wokwi-hc-sr04`, `GND.1`, `TRIG`...), whether a free account is needed just to run, and that the Serial Monitor accepts typed input: all written from memory. The docs host is not reachable from the cloud.

CI: job `python` runs 17 unit tests (protocol encode/parse and junk input, clamping, NaN to 0, the fake board's watchdog, obstacle reflex, double speed limit, garbage lines, lost replies, `close()` sends stop, Lesson 11's unchanged `DiffDriveOdometry` on the serial ticks, the sketch's constants and commands equal the Python copy, `diagram.json` is valid and its pins match the sketch) and the exercise starter/solution. Job `arduino-compile` compiles the sketch with `arduino-cli` for `arduino:avr:uno`.

### Needs PC testing (L14)

- The sketch inside Wokwi: parts load from `diagram.json`, LEDs react as the lesson says, the Serial Monitor takes input, the distance slider changes `D`.
- `SerialHardware` with a real board over USB (`pip install pyserial`, COM port name, baud 115200, a short delay after opening the port because many Arduino boards reset when a port opens).
- micro-ROS is only described, never run.

## Lesson 15 (voice to robot)

CI runs the offline tests and a real headless Gazebo + Nav2 run (turn, stop while driving, continue, arrive)
with software rendering and the rules only.

Needs PC testing:
- [ ] `sim.launch.py` with the Gazebo window in WSL, and the robot driving
- [ ] `voice_windows.py`: your microphone, and whether it reaches Ubuntu on 127.0.0.1:8765
- [ ] How long saying "stop" takes on your PC (Enter is the instant one)
- [ ] `nvidia-smi` memory while driving, with and without the window
- [ ] The Gemini planner with your key (CI never calls it)
- [ ] The Sesotho phrases, checked by a first-language speaker

The first real Gazebo + Nav2 run (this lesson's CI) found a Lesson 6 bug: the lidar saw the robot's own wheels,
so Nav2 refused to drive. The lidar is now 3 cm higher (`lesson-6/robot.urdf`).

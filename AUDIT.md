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
- The `cp /mnt/c/Users/$USER/Downloads/...` step in Part 4: depends on the Windows user name and where the ZIP was unzipped.
- Gazebo and turtlesim windows through WSLg, and Gazebo with the GTX 1660 SUPER.
- All Python scripts and launch files against a real ROS 2 Jazzy: runtime behaviour such as the turtle escaping the wall margin, `ros2 launch demo.launch.py` from a plain file path, and `-p speed:=3.0` reaching the node in the exercise.
- Exact log timestamps and `ros2 topic echo` formatting shown in "Expected" blocks.

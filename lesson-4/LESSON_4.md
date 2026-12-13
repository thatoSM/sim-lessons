# Lesson 4: A differential-drive robot in Gazebo

By the end you will have your own two-wheeled robot driving in Gazebo, controlled by a ROS 2 topic, and you will read its position back from `/odom`.
Time: about 90 minutes. Cost: free. You need Lessons 0 to 3 finished (Gazebo works, you can launch things).

> **Honest note:** this lesson was written without a real Gazebo to run it on. Every package, executable, plugin and setting name was checked against the official Jazzy `ros_gz` and Gazebo Harmonic sources, and CI checks the files parse, but the first real run is on your PC. If something fails, see "Common problems" at the bottom.

## Part 1: The ideas

- **Gazebo (Harmonic)** is the simulator: it runs physics (gravity, wheels gripping the floor) and draws the 3D window. It has its **own** message system, separate from ROS 2.
- **URDF** (`robot.urdf`): a text file describing the robot: parts (**links**), how they connect (**joints**), their size and weight. ROS tools read it.
- **World** (`world.sdf`): a text file describing the place the robot lives: floor, light, and the *systems* (physics, the 3D scene) Gazebo should run.
- **Plugin**: extra code Gazebo loads. Ours is `DiffDrive`: you give it a speed and a turn rate, it spins the left and right wheel to match. This is how a **differential-drive** robot (two powered wheels, one ball at the back) works: both wheels forward = straight, different speeds = a curve, opposite directions = spin on the spot.
- **Bridge** (`ros_gz_bridge`): translates between Gazebo messages and ROS 2 messages. Without it, ROS 2 and Gazebo cannot hear each other.
- **Odometry** (`/odom`): the robot's own estimate of where it is, computed from how far the wheels turned. It starts at (0, 0) wherever the robot was spawned and drifts over time.
- **TF**: ROS's system for "where is frame A relative to frame B". Our chain is `odom` -> `base_footprint` -> `base_link`.

## Part 2: Read the files

Open them side by side with this text (in Windows, `\\wsl$\Ubuntu-24.04\home\<you>\sim-lessons\lesson-4` works in File Explorer, or use `nano` in Ubuntu).

1. `robot.urdf`: look for `<link name="base_link">` (the body), the two `*_wheel_joint` joints with `type="continuous"` (they spin forever), and the `<plugin ... DiffDrive>` at the bottom. Its settings `wheel_separation` (0.34 m between wheels) and `wheel_radius` (0.1 m) must match the geometry above, or the robot will drive the wrong distance.
2. `world.sdf`: three `<plugin>` lines (physics, user commands, scene) plus a floor and a sun.
3. `sim.launch.py`: four things start: Gazebo, `robot_state_publisher`, `create` (puts the robot into Gazebo), and the bridge. The bridge arguments look like `/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist`: topic, ROS type, then `]` or `[` for direction, then the Gazebo type. `]` means ROS to Gazebo (commands go in), `[` means Gazebo to ROS (odometry comes out).

## Part 3: Launch it

Window 1:

```bash
cd ~/sim-lessons && git pull
cd lesson-4
ros2 launch sim.launch.py
```

Expected: after 10 to 60 seconds (first start is slow) a Gazebo window opens showing a grey floor and a small blue robot. In the terminal you see lines like `Creating GZ->ROS Bridge: [/odom ...]`.

Window 2:

```bash
ros2 topic list
```

Expected: includes `/cmd_vel`, `/odom`, `/tf`, `/clock` and `/robot_description`.

## Part 4: Drive it

In window 2, publish a command 10 times a second: forward 0.3 m/s while turning 0.4 rad/s:

```bash
ros2 topic pub --rate 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}, angular: {z: 0.4}}"
```

Expected: the robot drives in a circle (radius = 0.3 / 0.4 = 0.75 m). Press `Ctrl+C` to stop publishing.

> **It keeps going!** The `DiffDrive` plugin remembers the last command. Stopping the publisher does **not** stop the robot. Send an explicit stop:
> ```bash
> ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}"
> ```

Optional keyboard driving: `sudo apt install -y ros-jazzy-teleop-twist-keyboard`, then `ros2 run teleop_twist_keyboard teleop_twist_keyboard` and use the keys it prints.

## Part 5: Read the odometry

```bash
ros2 topic echo /odom --once
```

Expected: a block with `header.frame_id: odom`, `child_frame_id: base_footprint`, and a `pose.pose.position` with x and y values. Now run our reader while the robot drives:

```bash
cd ~/sim-lessons/lesson-4
python3 read_odom.py
```

Expected: one line per second like `x=0.42 y=0.11 yaw=0.55`. Quaternions (`orientation`) are hard to read, so `read_odom.py` turns them into a single heading angle called **yaw** (radians, 0 = facing forward along x, positive = turning left).

Check the frames connect:

```bash
ros2 run tf2_tools view_frames
```

Expected: it writes `frames_<date>.pdf`. It shows `odom` -> `base_footprint` -> `base_link` -> wheels/caster.

Stop everything with `Ctrl+C` in the launch window.

## Windows, WSL and GPU notes

- Gazebo's window uses **WSLg** (built into Windows 11 and recent Windows 10). If `gz sim` worked in Lesson 0, this works.
- Your GTX 1660 SUPER is used through the normal Windows NVIDIA driver (do **not** install a Linux NVIDIA driver inside WSL). If the window is black or crashes, try these in order, then relaunch:
  1. `export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA` (picks the NVIDIA card instead of the CPU renderer)
  2. `export LIBGL_ALWAYS_SOFTWARE=1` (slow but safe: uses the CPU)
  3. Update your Windows NVIDIA driver, then run `wsl --shutdown` in PowerShell and start Ubuntu again.
- This lesson has no camera or lidar, so it is light. The simulation can also run without the window: use `gz_args` `-r -s` (server only) in `sim.launch.py`.

## Common problems

1. **Robot spawns but never moves.** The bridge is not running or the Gazebo world is paused. Check the launch terminal for bridge errors, and that the play button (bottom left in Gazebo) shows pause, not play.
2. **`Package 'ros_gz_sim' not found`.** Run `source /opt/ros/jazzy/setup.bash` (Lesson 0 puts this in `~/.bashrc`; a new Ubuntu window does it for you).
3. **Robot falls through the floor or flips.** Check `<mass>` and `<inertia>` were not edited to zero in `robot.urdf`.
4. **Robot drives the wrong distance.** `wheel_radius` and `wheel_separation` in the plugin must equal the real geometry.
5. **Robot drives backwards or spins when you go forward.** The two wheel joints must have the same `axis` and `rpy` and swapped `y` signs.
6. **Nothing printed by `read_odom.py`.** Odometry only flows through the bridge: `ros2 topic hz /odom` should show about 50 Hz.
7. **Gazebo window is black or very slow.** See the GPU notes above.
8. **`ros2 topic pub` complains about the message.** Quotes matter: wrap the whole `{...}` in double quotes.

## Quiz

Why does `DiffDrive` need `wheel_separation` and `wheel_radius`? What goes wrong if `wheel_radius` is set to 0.2 but the wheels are really 0.1?

## Try it yourself

Change `<mass>` of `base_link` from 4.0 to 40.0 in `robot.urdf` and relaunch. Does the robot still drive the same? (Think about what a heavier robot needs.)

## Exercise

Now do [EXERCISE.md](EXERCISE.md). **Try it before opening the solution folder.**

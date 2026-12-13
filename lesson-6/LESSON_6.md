# Lesson 6: Nav2, navigating a map

By the end you will click (or code) a goal and watch your robot plan a route through a room, avoid obstacles, and arrive.
Time: about 2 hours. Cost: free. You need Lessons 4 and 5 finished. This is the biggest lesson, so take breaks.

> **Honest note:** the Nav2 setup was tested in CI against a *pretend* robot and lidar (`nav_fake.launch.py`) on real ROS 2 Jazzy and real Nav2: it starts, localizes and reaches goals there. It has **not** been run with Gazebo and your graphics card. Package and launch names come from the official Jazzy Nav2 sources. See "Common problems" if anything fails.

## Part 1: The ideas

Nav2 is the standard ROS 2 navigation system. You give it a goal; it does everything else. The parts:

- **Map**: a picture of the room. White = free, black = wall. `map/map.pgm` is the picture, `map/map.yaml` says how big one pixel is (0.05 m) and where the picture sits in the world. Open `map.pgm` in any image viewer (Windows can open it with GIMP or Paint.NET; or just trust me, it is a 200 x 160 picture of a room with two blocks).
- **Map server**: publishes that map on `/map`.
- **Lidar**: the robot's eyes. Spinning laser, distance in 360 directions (`/scan`).
- **AMCL** (localization): answers "where am I **on the map**?" It scatters guesses (particles) and keeps the ones where the lidar scan matches the map walls. It publishes the transform `map` -> `odom`.
- **TF chain**: `map` -> `odom` -> `base_footprint` -> `base_link` -> `lidar_link`. Odometry (Lesson 4) is smooth but drifts; AMCL fixes the drift on the map. Both together give a position that is smooth *and* correct.
- **Planner**: finds a route on the map around walls (like Google Maps for robots).
- **Controller**: follows that route, avoiding things the lidar sees that are not on the map. (A PID follower like Lesson 5, but smarter.)
- **Costmaps**: the map with danger zones added around obstacles, so the robot keeps a safe distance. There is a big one for planning and a small local one around the robot.
- **Lifecycle nodes**: Nav2 nodes start in stages (`configure`, `activate`). `autostart` does that for you.
- **Action**: a goal that takes time. You send `navigate_to_pose`, get feedback (distance left), then a result.

## Part 2: Read the files

1. `make_world.py`: one list of boxes (`BOXES`) generates **both** the Gazebo world (`world.sdf`) and the map (`map/map.pgm`), so they can never disagree. Run `python3 make_world.py --check` to see they are in sync.
2. `robot.urdf`: Lesson 4's robot plus a `lidar_link` and a `gpu_lidar` sensor (360 beams, 10 times a second, range 0.12 to 8 m).
3. `nav_params.py`: loads Nav2's own parameter file from your install and changes only three things: AMCL's starting pose (so you do not have to click it), and the robot radius (0.3 m).
4. `nav.launch.py`: starts Gazebo, the robot, the bridge (now with `/scan`), Nav2's own `bringup_launch.py`, and RViz.
5. `nav_goal.py`: sends a goal in code using `nav2_simple_commander`.
6. `fake_world.py` + `nav_fake.launch.py`: the pretend-robot backup (Part 5).

## Part 3: Launch it

```bash
cd ~/sim-lessons && git pull
cd lesson-6
ros2 launch nav.launch.py
```

Expected, over about a minute: a Gazebo window with a room (brown walls, two blocks) and a blue robot with a red lidar on top; an RViz window; and lots of green `[lifecycle_manager]` lines ending in `Managed nodes are active`. In RViz you should see the map (grey room), the robot, red dots (the lidar hitting walls) and a cloud of small green arrows (AMCL particles) around the robot.

If the particles are scattered around the whole room, or the robot is not where the map says: click **2D Pose Estimate** in the RViz toolbar, then click-and-drag on the map where the robot really is (drag direction = facing).

## Part 4: Send a goal

**With the mouse:** click **Nav2 Goal** in the RViz toolbar, then click and drag at a free spot on the map (try the far top-right corner). Expected: a green path appears, and the robot drives there, going around the blocks.

**With code** (second Ubuntu window):

```bash
cd ~/sim-lessons/lesson-6
python3 nav_goal.py 3.0 2.0
```

Expected: `Waiting for Nav2 to be ready...`, `Going to x=3.0 y=2.0 yaw=0.0`, a countdown like `5.31 m to go`, then `Arrived!`.

**With a single command** (no Python):

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: map}, pose: {position: {x: 3.0, y: 2.0}, orientation: {w: 1.0}}}}" --feedback
```

Now put a goal **inside a wall** or in a spot the robot cannot fit. Nav2 refuses it or fails. That is correct behaviour, and it is what the costmap is for.

Add an obstacle that is **not on the map**: in Gazebo, use the Box button in the toolbar, drop a box in the robot's path, and send the goal again. The local costmap sees it with the lidar and the robot drives around it.

## Part 5: No Gazebo? Use the pretend robot

If Gazebo is slow or crashes, everything except the 3D window works without it:

```bash
cd ~/sim-lessons/lesson-6
ros2 launch nav_fake.launch.py
```

Then open RViz yourself (`ros2 launch nav2_bringup rviz_launch.py`) and use the same goals as above. `fake_world.py` plays the robot and lidar using the same map file.

## Windows, WSL and GPU notes

- The lidar is rendered on the graphics card by the Gazebo **Sensors** system (`ogre2` engine), which is the most likely thing to fail under WSL. Symptoms: Gazebo crashes at start, or `/scan` is empty (`ros2 topic hz /scan` prints nothing).
- Try, in order: `export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA` then relaunch; edit `RENDER_ENGINE = 'ogre'` in `make_world.py`, run `python3 make_world.py`, relaunch; `export LIBGL_ALWAYS_SOFTWARE=1`; or use Part 5.
- Gazebo plus Nav2 plus RViz together use a lot of CPU. With a Ryzen 5 3600 and 16 GB it should run, but close the browser. Check that WSL has enough memory: in `C:\Users\<you>\.wslconfig` put `[wsl2]` and `memory=10GB`, then `wsl --shutdown`.

## Common problems

1. **Robot does not move after a goal.** `ros2 topic echo /cmd_vel --once`. If nothing comes out, Nav2 is not active (check the launch log for red errors). If something comes out, the bridge or DiffDrive is the problem (Lesson 4).
2. **`Timed out waiting for transform from base_link to map`.** AMCL has no pose. Use **2D Pose Estimate** in RViz, and check `ros2 topic hz /scan`.
3. **Particles never settle / robot jumps around.** The map and the world disagree, or the scan is not arriving. Run `python3 make_world.py --check` and `ros2 topic hz /scan`.
4. **Costmap shows nothing / `Sensor origin out of bounds`.** The lidar frame is wrong. `ros2 topic echo /scan --once` should show `frame_id: lidar_link`.
5. **`Goal failed` right away.** The goal is in a wall or inside the inflated zone near one. Pick a spot at least 0.6 m from walls.
6. **Robot spins and "Failed to make progress".** Wheels slipping or too tight a gap. Try the Part 5 pretend robot to see whether it is physics or settings.
7. **`waitUntilNav2Active` waits forever.** Nav2 did not start. Look at the launch window for the first red line.
8. **Changed `nav_params.py` but nothing changed.** Relaunch: it rewrites the temporary file each launch.

## Quiz

AMCL publishes the transform `map` -> `odom`, not `map` -> `base_footprint`. Why split it in two instead of correcting the robot's position directly?

## Try it yourself

In `nav_params.py` change `ROBOT_RADIUS` from 0.3 to 0.5 and relaunch. Send a goal into the narrow gap between block A and the west wall. What happens, and why?

## Exercise

Now do [EXERCISE.md](EXERCISE.md). **Try it before opening the solution folder.**

# Lesson 5: A PID controller that follows waypoints

By the end you will have a controller that reads `/odom`, steers the Lesson 4 robot through four corners of a square, and you will tune it with P, I and D settings.
Time: about 90 minutes. Cost: free. You need Lessons 3 and 4 finished.

> **Honest note:** the control maths is tested by automatic tests (and with a pretend robot inside real ROS in CI), but it was never run against the real Gazebo robot. If it misbehaves there, see "Common problems" at the bottom. Gains that look fine in the pretend robot may need small changes in Gazebo.

## Part 1: The ideas

Lesson 4's square was **open-loop**: "drive forward 5 seconds, then turn". It never looked at where the robot actually was, so it drifted. A **controller** is **closed-loop**: it measures, compares with the goal, and corrects, many times a second.

- **Error** = goal minus reality. Here: the angle you still need to turn to face the next waypoint.
- **PID** turns the error into a correction:
  - **P** (proportional): correction = `kp * error`. Big error, big turn. Alone it often wobbles around the goal.
  - **I** (integral): adds up the error over time (`ki`). Fixes an error that never quite goes away (like a robot with one wheel slightly weaker). Too much causes slow overshoot.
  - **D** (derivative): reacts to how fast the error is changing (`kd`). It brakes the correction as you arrive and calms wobble. Too much makes it twitchy.
- **Waypoint**: a point (x, y) to visit. We aim at the first, and when we are within `tolerance` metres we switch to the next.

## Part 2: Read the code

Three small files, none of which needs ROS to run:

1. `pid.py`: the `PID` class, about 25 lines. Find the three terms in the last line of `update`. Notice the **anti-windup** clamp: without it, a stuck robot would pile up a huge integral.
2. `controller.py`: `WaypointController.update(x, y, yaw, dt)` returns a forward speed and a turn rate. The heading error is wrapped into -pi..pi by `wrap_angle` so the robot never turns 350 degrees when 10 would do.
3. `follow_waypoints.py`: the ROS node. It is only plumbing: odometry in, `WaypointController`, `cmd_vel` out, with parameters from Lesson 3 (`kp`, `ki`, `kd`, `max_speed`, `tolerance`, `waypoints`).

## Part 3: Try it with a pretend robot (30 seconds, no Gazebo)

```bash
cd ~/sim-lessons && git pull
cd lesson-5
python3 sim_test.py
```

Expected: four lines like `t=  5.4s reached waypoint 1 at x=1.90 y=0.00`, ending with `done=True`. Open `sim_test.py`, change `KP, KI, KD`, and run again. Try `KP = 8.0`, then `KD = 0.0`, then `KP = 0.3`, and watch the times and positions change. This loop is how real engineers tune before touching a robot.

Run the automatic tests too:

```bash
python3 -m unittest discover tests
```

Expected: `Ran 9 tests ... OK`.

## Part 4: Run it in Gazebo

```bash
cd ~/sim-lessons/lesson-5
ros2 launch follow.launch.py
```

Expected: Gazebo starts (as in Lesson 4), and after 15 seconds the robot drives to (2, 0), then (2, 2), then (0, 2), then back to (0, 0). The terminal prints `reached waypoint 1 of 4 at x=1.9x y=0.0x` and so on, then `all waypoints done, stopping`.

> Positions are measured from where the robot **spawned**, because `/odom` starts at (0, 0) there.

Tune it live. In a second window, while it drives:

```bash
ros2 param set /follower kp 4.0
ros2 param set /follower kd 0.0
ros2 param get /follower kp
```

Expected: `Set parameter successful`. With `kd` 0.0 and a high `kp`, you should see more wobble in the turns.

No Gazebo handy (slow PC, or it crashes)? Use the pretend robot in real ROS instead:

```bash
python3 fake_robot.py &
python3 follow_waypoints.py --ros-args --params-file params.yaml
```

(`fg` then `Ctrl+C` stops the first one.)

## Common problems

1. **Nothing moves.** The follower waits for `/odom`. Check `ros2 topic hz /odom`; if empty, Gazebo or the bridge is not up (Lesson 4).
2. **Robot circles forever around a waypoint.** `tolerance` is too small for the speed, or `max_speed` is too high so it overshoots. Raise `tolerance` to 0.15 or lower `max_speed`.
3. **It wobbles a lot.** `kp` too high or `kd` too low. Try `kp` 1.5, `kd` 0.3.
4. **It turns slowly and drives wide.** `kp` too low.
5. **Heading never settles when `ki` is big.** Integral too strong. Keep `ki` at 0.0 for this lesson.
6. **`ModuleNotFoundError: controller`.** Run commands from inside the `lesson-5` folder.
7. **The robot starts before Gazebo is ready.** The launch file waits 15 seconds; on a slow PC raise `period=15.0` in `follow.launch.py`.

## Quiz

The robot overshoots the turn and swings back and forth before settling. Which of P, I or D would you turn **up** to calm it, and why?

## Try it yourself

In `params.yaml` change the `waypoints` to a triangle (three points) and relaunch.

## Exercise

Now do [EXERCISE.md](EXERCISE.md). **Try it before opening the solution folder.**

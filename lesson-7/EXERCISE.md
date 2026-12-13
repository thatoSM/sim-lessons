# Lesson 7 exercise: add a `max_turn` parameter in C++

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

The Python and C++ followers limit the turn rate to 1.5 rad/s, fixed inside the code. Add a parameter `max_turn` (default 1.5) to the **C++ node** so you can change it with `ros2 param set /follower max_turn 0.5`, with no rebuild.

## Steps

1. Copy the starter over the node file:

```bash
cp ~/sim-lessons/lesson-7/exercise/follow_waypoints.cpp ~/sim-lessons/lesson-7/follower_cpp/src/follow_waypoints.cpp
```

2. Open that file. It has two `TODO` comments, in the constructor and in `on_timer`. The lines around them show exactly the pattern to copy.
3. Rebuild and run:

```bash
cd ~/ros2_ws && colcon build && source install/setup.bash
ros2 run follower_cpp follow_waypoints --ros-args -p max_turn:=0.5
```

4. In a second window, check:

```bash
ros2 param get /follower max_turn
```

Expected: `Double value is: 0.5`. With the simulation running, the robot should now take wide, slow turns at corners.

## Stuck?

- `declare_parameter` first, `get_parameter` later: the same order as Lesson 3.
- The turn limit lives in the PID: `pid.out_limit`.
- `get_parameter("max_turn").as_double()` returns the number.
- Compile error? Read only the first `error:` line. Missing `;` is the usual cause.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/follow_waypoints.cpp`.

When you are done, restore the original with `git checkout lesson-7/follower_cpp/src/follow_waypoints.cpp` (from `~/sim-lessons`) if you want a clean copy.

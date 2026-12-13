# Lesson 3 exercise: set parameters from the launch file

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

Make a launch file that starts turtlesim and the driver with **speed 3.0 and margin 3.0**, set directly in the launch file (not in `params.yaml`).

## Steps

1. Open `exercise/exercise.launch.py`. It has two `TODO` comments. Fill them in.
2. Run it:

```bash
cd ~/sim-lessons/lesson-3
ros2 launch exercise/exercise.launch.py
```

3. In a second Ubuntu window check your work:

```bash
ros2 param get /driver speed
ros2 param get /driver margin
```

Expected: `Double value is: 3.0` for both. The turtle should turn well before it reaches the walls.

## Stuck?

- `Double value is: 1.0`: your `-p` arguments did not reach the driver. They must come **after** `'--ros-args'`.
- Nothing starts: read the error; a missing comma between list items is the usual cause.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/exercise.launch.py`.

# Lesson 6 exercise: patrol

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

Write a script that sends the robot to three spots in turn, then back home, and stops if any trip fails.

## Steps

1. Open `exercise/patrol.py`. It has three `TODO` comments.
2. Start Nav2 in window 1 (`ros2 launch nav.launch.py`, or `ros2 launch nav_fake.launch.py` for no Gazebo).
3. Run your script in window 2:

```bash
cd ~/sim-lessons/lesson-6
python3 exercise/patrol.py
```

Expected: the robot visits your spots one by one and returns to (-3, -2), printing which spot it is heading to.

Choose spots on free floor. The room is x from -5 to 5 and y from -4 to 4; the blocks are at x -1.5..-0.5, y -0.5..2.5 and x 0..3, y -1.5..-0.5.

## Stuck?

- `go(navigator, x, y)` already drives to one point and tells you if it worked. You only need a loop.
- A `for` loop over `SPOTS`, with `if not go(...)` and `break`.
- Python's `for ... else` runs the `else` part only when the loop was not broken, a neat way to say "only go home if everything worked".
- Still stuck after 20 minutes: open `solution_try_first_before_opening/patrol.py`.

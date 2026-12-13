# Lesson 5 exercise: follow a line

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

The robot starts on the line `y = 0` facing along +x. Make it drive to the straight line `y = 1.0` and then stay on it, using your own PID call. No waypoints this time: the error is the **sideways distance to the line**.

## Steps

1. Open `exercise/line_follower.py`. It has three `TODO` comments inside `LineController.update`.
2. Check your work **without Gazebo**:

```bash
cd ~/sim-lessons/lesson-5
python3 check_exercise.py
```

Expected at first: `NOT YET ...` (the TODOs are not done). When you are done: `PASS`. It also prints the final y (should be about 1.0) and how far it overshot.

3. Then try it in the simulator. Window 1: `cd ~/sim-lessons/lesson-4 && ros2 launch sim.launch.py`. Window 2:

```bash
cd ~/sim-lessons/lesson-5
python3 exercise/line_follower.py
```

Expected: the robot curves left onto the line `y = 1` and drives straight along it.

## Stuck?

- Error = `line_y - y`. Positive means the line is on your left, so the robot must turn left (positive `angular.z`).
- The result of `self.pid.update(error, dt)` is the turn rate.
- It overshoots wildly: D (`kd`) is what calms it. What happens at `kd=0.0`? That is TODO 3.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/line_follower.py`.

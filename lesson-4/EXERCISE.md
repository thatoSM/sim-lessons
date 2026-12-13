# Lesson 4 exercise: drive a square

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

Make the robot drive a 1 m x 1 m square (forward, turn 90 degrees, four times) and stop, using only `cmd_vel` and timing. This is called **open-loop** control: no sensors, just "go for N seconds".

## Steps

1. Open `exercise/square.py`. It has three `TODO` comments. Fill them in.
2. Start the simulation in window 1: `cd ~/sim-lessons/lesson-4 && ros2 launch sim.launch.py`
3. Run your node in window 2:

```bash
cd ~/sim-lessons/lesson-4
python3 exercise/square.py
```

4. Watch the robot, and in window 3 run `python3 read_odom.py`.

Expected: it traces roughly a square and stops. It will **not** end exactly where it started. That is the point of the next lesson: use `/odom` to correct the error (closed-loop control).

## Stuck?

- The robot does not move: the TODO values are still 0.0, so the node does nothing.
- It spins forever and never goes forward: check the `elif` order and the seconds you calculated.
- Time = distance / speed, and time = angle / turn speed.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/square.py`.

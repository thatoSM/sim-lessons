# Lesson 2 exercise: stop at the line

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

Write a node that drives the turtle forward and **stops when its x position reaches 8.0**.

## Steps

1. Start turtlesim in window 1: `ros2 run turtlesim turtlesim_node`
2. Open `exercise/stopper.py`. It has three `TODO` comments. Fill them in.
3. Run it in window 2:

```bash
cd ~/sim-lessons/lesson-2
python3 exercise/stopper.py
```

Expected: the turtle (starts in the middle, facing right) glides right and stops about three quarters across the window. Press `Ctrl+C` to quit.

To try again, reset the turtle in window 3: `ros2 service call /reset std_srvs/srv/Empty`.

## Stuck?

- Turtle does not move: is `turtlesim_node` running? Check `ros2 topic list` for `/turtle1/pose`.
- It never stops: print `msg.x` with `self.get_logger().info(str(msg.x))` to see the values.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/stopper.py`.

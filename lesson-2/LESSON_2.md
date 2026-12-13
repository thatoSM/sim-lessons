# Lesson 2: Drive a turtle

By the end you will move a simulated turtle with your own Python node and read where it is.
Time: about 45 minutes. Cost: free. You need Lessons 0 and 1 finished.

> **Honest note:** this code was written without a real ROS 2 install to run it on. It follows the official Jazzy turtlesim and Twist examples. If something fails, see "Common problems" at the bottom.

## Part 1: The ideas

- **turtlesim**: a tiny 2D simulator that comes with ROS. A turtle sits in an 11 x 11 world. It is the "hello world" of robot driving.
- **`/turtle1/cmd_vel`**: the topic the turtle listens to for driving commands. Real robots use the same pattern.
- **Twist**: the message type for "move like this". `linear.x` is speed forward. `angular.z` is how fast to spin. Everything else stays 0 for this turtle.
- **Pose**: the message turtlesim publishes on `/turtle1/pose`: `x`, `y`, and `theta` (the direction it faces, in radians).

So driving a robot is just: **publish a Twist** to move it, **subscribe to Pose** to know where it is.

## Part 2: Start turtlesim

Open Ubuntu and run:

```bash
cd ~/sim-lessons && git pull
ros2 run turtlesim turtlesim_node
```

Expected: a blue window with a turtle in the middle opens (it uses WSLg, as Gazebo did in Lesson 0). The terminal prints `Spawning turtle [turtle1] at x=[5.544445], y=[5.544445], theta=[0.000000]`.

Try the keyboard first. In a second Ubuntu window:

```bash
ros2 run turtlesim turtle_teleop_key
```

Click that window and press the arrow keys. The turtle drives. Press `Ctrl+C` when done.

## Part 3: Look at the topics

```bash
ros2 topic list
ros2 topic echo /turtle1/pose
```

Expected: `x`, `y`, `theta`, `linear_velocity`, `angular_velocity`, many times a second. Drive with the keys and watch them change. Now publish one Twist by hand:

```bash
ros2 topic pub --once /turtle1/cmd_vel geometry_msgs/msg/Twist "{linear: {x: 2.0}}"
```

The turtle moves forward a short way. That is exactly what our node will do in code.

## Part 4: Run the driving node

Read `drive.py` first. The key parts:

1. `create_publisher(Twist, 'turtle1/cmd_vel', 10)`: our way to send driving commands.
2. `create_subscription(Pose, 'turtle1/pose', ...)`: our way to read where the turtle is. We store the latest one in `self.pose`.
3. `on_timer` runs 10 times a second. Near a wall it turns while creeping forward (`angular.z` plus a little `linear.x`; turning on the spot would never get it out of the danger zone), otherwise it goes forward at full speed (`linear.x`). A new `Twist()` starts at all zeros, so anything we do not set means "do nothing".
4. `on_report` prints the position once a second.

With turtlesim still running:

```bash
cd ~/sim-lessons/lesson-2
python3 drive.py
```

Expected: the turtle drives right, turns near the wall, and keeps going; the terminal prints lines like:

```
[INFO] [...] [driver]: x=7.12 y=5.54 heading=0.00
```

Press `Ctrl+C` to stop. (The turtle keeps its last command for a moment, then stops by itself.)

## Common problems

1. **No turtle window appears.** WSLg is needed for windows. See Problem 3 in Lesson 0 (`wsl --update`, then `wsl --shutdown`). Windows 10 without WSLg cannot show it.
2. **`No module named 'turtlesim'`.** The package is missing. Run `sudo apt install -y ros-jazzy-turtlesim`.
3. **Turtle does not move.** Is `turtlesim_node` still running? `ros2 topic list` must show `/turtle1/cmd_vel`. Topic names must match exactly.
4. **Turtle loops near the edge.** Normal: it makes a small U-turn when it gets within `MARGIN` of a wall. Try editing `MARGIN`.
5. **`ros2: command not found`.** Open a new Ubuntu window or `source /opt/ros/jazzy/setup.bash`.

## Quiz

Which message field makes the turtle go forward, and which makes it turn?

## Try it yourself

Change `cmd.linear.x = 1.0` to `3.0` in `drive.py`. What happens at the walls?

## Exercise

Now do [EXERCISE.md](EXERCISE.md). **Try it before opening the solution folder.**

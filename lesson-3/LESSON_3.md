# Lesson 3: Launch files and parameters

By the end you will start a whole robot setup with one command and change its settings without editing code.
Time: about 45 minutes. Cost: free. You need Lessons 0 to 2 finished.

> **Honest note:** this code was written without a real ROS 2 install to run it on. It follows the official Jazzy launch and parameter tutorials, with one shortcut (see Part 3). If something fails, see "Common problems" at the bottom.

## Part 1: The ideas

- **Launch file**: a Python file that lists what to start. In Lesson 2 you used two windows (turtlesim, then your driver). A launch file starts both with one command.
- **Parameter**: a named setting inside a node, like `speed`. You can change it without editing code.
- **YAML file**: a plain text file of settings, here `params.yaml`.

## Part 2: Parameters in the driver

Open `drive_param.py` and compare it with Lesson 2's `drive.py`. Two changes:

1. `declare_parameter('speed', 1.0)`: "I have a setting called `speed`, default 1.0."
2. `get_parameter('speed').value`: read it. We read it every time the timer fires, so changes while running take effect.

Try it. Window 1:

```bash
cd ~/sim-lessons && git pull
ros2 run turtlesim turtlesim_node
```

Window 2:

```bash
cd ~/sim-lessons/lesson-3
python3 drive_param.py
```

Window 3, while the turtle drives:

```bash
ros2 param list
ros2 param get /driver speed
ros2 param set /driver speed 3.0
```

Expected: `Double value is: 1.0`, then `Set parameter successful`, and the turtle speeds up. Press `Ctrl+C` in windows 1 and 2.

## Part 3: The launch file

Open `demo.launch.py`. It returns a list of things to start:

1. `Node(package='turtlesim', executable='turtlesim_node', name='sim')`: start turtlesim.
2. `ExecuteProcess(cmd=['python3', '.../drive_param.py', '--ros-args', '--params-file', '.../params.yaml'])`: run our script and hand it the YAML settings.

> **Shortcut:** in real ROS projects your node is an installed *package* and you would use `Node(...)` for it too. Packages need `colcon build`, which is more to learn, so here we run the script file directly with `ExecuteProcess`. You will use packages later.

Open `params.yaml`: `driver:` is the node name, then `speed: 2.0` and `margin: 2.0`.

Launch everything with one command:

```bash
cd ~/sim-lessons/lesson-3
ros2 launch demo.launch.py
```

Expected: the turtlesim window opens, the turtle drives faster than in Lesson 2 and turns earlier. Check the settings came from the YAML file (second window):

```bash
ros2 param get /driver speed
```

Expected: `Double value is: 2.0`. Press `Ctrl+C` in the launch window to stop both programs.

## Common problems

1. **`ros2 launch` says file not found.** Run it from `~/sim-lessons/lesson-3` and spell the file name exactly.
2. **Speed still 1.0.** The node name in `params.yaml` (`driver`) must match the name in `drive_param.py`.
3. **`Parameter ... not declared`.** `declare_parameter` must come before `get_parameter`.
4. **YAML errors.** YAML uses spaces, never tabs, and the indentation matters.
5. **Turtle window missing.** See Lesson 2, Problem 1.
6. **`ros2: command not found`.** Open a new Ubuntu window or `source /opt/ros/jazzy/setup.bash`.

## Quiz

Why do we call `declare_parameter` before we can set a parameter?

## Try it yourself

Edit `speed` in `params.yaml` to `0.5` and launch again. What changes?

## Exercise

Now do [EXERCISE.md](EXERCISE.md). **Try it before opening the solution folder.**

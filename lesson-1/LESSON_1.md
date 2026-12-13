# Lesson 1: Nodes and topics

By the end you will have written two small programs in Python that send messages to each other.
Time: about 45 minutes. Cost: free. You need Lesson 0 finished.

> **Honest note:** this code was written without a real ROS 2 install to run it on. It follows the official ROS 2 Jazzy "publisher and subscriber" tutorial closely. If something fails, see "Common problems" at the bottom.

## Part 1: The ideas

- **Node**: one small program that does one job (read a sensor, drive a motor). A robot is many nodes.
- **Topic**: a named channel, like a radio station. `/chatter` is the name of one.
- **Publisher**: a node that sends messages to a topic.
- **Subscriber**: a node that listens to a topic. Many nodes can listen to one topic.
- **Message type**: what a message looks like. We use `String`, which holds one piece of text.

The talker and listener never know about each other. They only know the topic name. That is why you can swap parts of a robot without rewriting the rest.

## Part 2: Get the files into Ubuntu

Open Ubuntu (Start menu > **Ubuntu 24.04**) and run:

```bash
git clone https://github.com/thatoSM/sim-lessons ~/sim-lessons
cd ~/sim-lessons/lesson-1
```

Next time, update with `cd ~/sim-lessons && git pull`.

Check ROS is ready:

```bash
ros2 --help
```

Expected: a list of commands. If you get `command not found`, see Problem 1.

## Part 3: Read the talker

Open `talker.py` (in Ubuntu: `nano talker.py`, leave with `Ctrl+X`). The five important lines:

1. `class Talker(Node)`: our program *is a* ROS node.
2. `create_publisher(String, 'chatter', 10)`: "I will send Strings on `/chatter`."
3. `create_timer(1.0, self.on_timer)`: "call `on_timer` every second."
4. `self.publisher.publish(msg)`: send the message.
5. `rclpy.spin(node)`: stay alive and keep the timer going until you press `Ctrl+C`.

`listener.py` is the mirror image: `create_subscription(String, 'chatter', self.on_message, 10)` means "call `on_message` for every message that arrives."

## Part 4: Run them

Window 1:

```bash
cd ~/sim-lessons/lesson-1
python3 talker.py
```

Expected, one line per second:

```
[INFO] [1700000000.123456789] [talker]: Publishing: "Hello from Python: 0"
```

Open a second Ubuntu window (Start menu > Ubuntu 24.04 again) and run:

```bash
cd ~/sim-lessons/lesson-1
python3 listener.py
```

Expected:

```
[INFO] [1700000001.123456789] [listener]: I heard: "Hello from Python: 5"
```

The numbers in the brackets are timestamps and will differ.

## Part 5: Look inside with ROS tools

In a third window (leave the talker running):

```bash
ros2 node list          # shows /talker (and /listener if running)
ros2 topic list         # shows /chatter
ros2 topic echo /chatter    # prints messages like a listener
ros2 topic info /chatter    # shows the type and how many publishers/subscribers
```

Press `Ctrl+C` in every window when done.

## Common problems

1. **`ros2: command not found` or `No module named 'rclpy'`.** ROS is not loaded in this window. Open a new Ubuntu window, or run `source /opt/ros/jazzy/setup.bash`.
2. **Listener hears nothing.** Is the talker still running? Run `ros2 topic list`. Both windows must be Ubuntu windows on the same PC.
3. **`python3: can't open file`.** You are in the wrong folder. Run `cd ~/sim-lessons/lesson-1`.
4. **Using a Python virtual environment?** Leave it (`deactivate`). ROS uses the system Python.

## Quiz

If you start two listeners and one talker, how many listeners hear each message?

## Try it yourself

Change the timer in `talker.py` from `1.0` to `0.2`. What changes in the listener window?

## Exercise

Now do [EXERCISE.md](EXERCISE.md). **Try it before opening the solution folder.**

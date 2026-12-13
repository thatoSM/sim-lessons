# Lesson 7: Rewrite one hot node in C++

By the end you will have built a real ROS 2 C++ package with `colcon`, run it in place of the Lesson 5 Python follower, and measured how the two compare.
Time: about 2 hours. Cost: free. You need Lessons 4 and 5 finished. You do **not** need to know C++: we read it side by side with the Python you already understand.

> **Honest note:** the package builds and its unit tests pass in CI on real ROS 2 Jazzy, and CI runs the node against a pretend robot (the Lesson 5 `fake_robot.py`). It has not been run with Gazebo on your PC. If a command fails, see "Common problems".

## Part 1: The ideas

- A **hot node** is one that does a lot of work, very often: a control loop at 1000 times a second, or one chewing through camera images or point clouds. It is the node a profiler shows eating the CPU.
- **Python is great for ROS** (fast to write, easy to change). **C++** runs the same logic much faster and with steadier timing, but takes longer to write and must be *built* before it runs.
- **Rule: measure first.** Rewrite only the node that is actually too slow. Our follower is *not* one of those (you will see why in Part 3). We rewrite it anyway because it is the best way to learn the C++ side of ROS with logic you already know.
- A **package** is how ROS finds your code. Python scripts could run by file path (Lessons 1 to 6). C++ must be a package: `package.xml` (name and dependencies), `CMakeLists.txt` (how to build and install), then **colcon** (the build tool) compiles it into an `install/` folder. You then `source install/setup.bash` so ROS can see it.

Python and C++ side by side:

| Python (`rclpy`, Lesson 5) | C++ (`rclcpp`, this lesson) |
|---|---|
| `class Follower(Node)` | `class Follower : public rclcpp::Node` |
| `self.declare_parameter('kp', 2.0)` | `declare_parameter("kp", 2.0);` |
| `self.get_parameter('kp').value` | `get_parameter("kp").as_double()` |
| `self.create_publisher(Twist, 'cmd_vel', 10)` | `create_publisher<geometry_msgs::msg::Twist>("cmd_vel", 10)` |
| `self.create_timer(0.05, self.on_timer)` | `create_wall_timer(50ms, [this]() {on_timer();})` |
| `self.get_logger().info(...)` | `RCLCPP_INFO(get_logger(), ...)` |
| `rclpy.spin(node)` | `rclcpp::spin(node)` |

## Part 2: Read the package

```
lesson-7/follower_cpp/
  package.xml                      name + dependencies (rclcpp, geometry_msgs, nav_msgs)
  CMakeLists.txt                   what to build (the node, a benchmark, the tests) and where to install
  include/follower_cpp/pid.hpp          the PID, same as lesson-5/pid.py
  include/follower_cpp/controller.hpp   the waypoint logic, same as lesson-5/controller.py
  src/follow_waypoints.cpp         the ROS node (plumbing only)
  src/bench.cpp                    timing program (no ROS)
  test/test_controller.cpp         unit tests (the same checks as the Python tests)
  launch/follow.launch.py, config/params.yaml
```

Open `pid.hpp` next to `lesson-5/pid.py`. Spot the differences: types (`double`), `{ }` instead of indentation, `;` at line ends, and `std::optional<double>` where Python used `None`. The logic is identical. Notice the node file is mostly the same shape as `follow_waypoints.py`: the logic lives in `controller.hpp`, so the node is only plumbing.

## Part 3: Build, test, compare

```bash
cd ~/sim-lessons && git pull
mkdir -p ~/ros2_ws/src
ln -s ~/sim-lessons/lesson-7/follower_cpp ~/ros2_ws/src/follower_cpp
cd ~/ros2_ws
colcon build
source install/setup.bash
```

Expected: `Starting >>> follower_cpp`, then `Finished <<< follower_cpp [20s]` (first build 20 to 90 seconds), `Summary: 1 package finished`. Warnings are worth reading; errors are not expected.

Run the unit tests:

```bash
colcon test
colcon test-result --verbose
```

Expected: a last line like `Summary: 8 tests, 0 errors, 0 failures, 0 skipped` (the exact number can differ; what matters is **0 errors, 0 failures**).

Now the comparison:

```bash
~/ros2_ws/install/follower_cpp/lib/follower_cpp/follower_bench
python3 ~/sim-lessons/lesson-7/bench.py
```

Expected: two lines like `C++:    0.084 microseconds per control step` and `Python: 0.929 microseconds per control step` (these are what the GitHub CI machine measured). Your numbers will differ, but C++ should be about ten times faster.

**Read it honestly.** One control step is under one microsecond in *both* languages. The loop runs every 50 000 microseconds (20 Hz), so both use well under 0.01% of the time. Rewriting this node in C++ changes nothing you could see on the robot. C++ would matter at 1000 Hz, or with big data (images, point clouds), or on a tiny computer: that is when you profile first and then rewrite.

## Part 4: Run it with the robot

Window 1 (the Lesson 4 simulation):

```bash
cd ~/sim-lessons/lesson-4
ros2 launch sim.launch.py
```

Window 2:

```bash
source ~/ros2_ws/install/setup.bash
ros2 launch follower_cpp follow.launch.py
```

Expected: the same square as Lesson 5 and the same log lines: `reached waypoint 1 of 4 ...`, then `all waypoints done, stopping`. Tune live, exactly as in Lesson 5: `ros2 param set /follower kp 3.0`.

No Gazebo? `python3 ~/sim-lessons/lesson-5/fake_robot.py` in one window and `ros2 run follower_cpp follow_waypoints` in another.

Check CPU use of the two versions while each runs (run the Python one from Lesson 5 for comparison):

```bash
top -b -n 1 | grep -E "follow_waypoints|python3"
```

Most of a node's cost in ROS is not the control maths but the middleware work (receiving and sending messages); that is where C++ saves a little more.

## Common problems

1. **`colcon: command not found`.** `sudo apt install -y ros-dev-tools` (Lesson 0 installs it; open a new Ubuntu window).
2. **`Package 'follower_cpp' not found`.** You did not `source ~/ros2_ws/install/setup.bash` in this window. Add it to `~/.bashrc` if you like.
3. **`Could not find a package configuration file provided by "nav_msgs"`.** `sudo apt install -y ros-jazzy-nav-msgs ros-jazzy-geometry-msgs`.
4. **Compile error with lots of red text.** Read only the **first** `error:` line; the rest is noise it caused. It names the file and line.
5. **I edited the C++ but nothing changed.** C++ must be rebuilt: `cd ~/ros2_ws && colcon build`, then source again in the window you run it from.
6. **Build is slow or the PC freezes.** `colcon build --parallel-workers 2`, and close other programs.
7. **Strange leftovers after big changes.** `cd ~/ros2_ws && rm -rf build install log` and build again.
8. **Benchmark is not faster.** You built without optimisation. `CMakeLists.txt` defaults to Release, but if you passed `-DCMAKE_BUILD_TYPE=Debug` it will be slow.

## Quiz

The C++ control step is about 10 times faster than the Python one, yet the robot drives exactly the same. Why? Name one situation where the difference would matter.

## Try it yourself

Rebuild with no optimisation and run the benchmark again:

```bash
cd ~/ros2_ws && colcon build --cmake-args -DCMAKE_BUILD_TYPE=Debug
~/ros2_ws/install/follower_cpp/lib/follower_cpp/follower_bench
```

How much slower is C++ now? Then go back with `-DCMAKE_BUILD_TYPE=Release`.

## Exercise

Now do [EXERCISE.md](EXERCISE.md). **Try it before opening the solution folder.**

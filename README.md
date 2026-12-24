# sim-lessons

Beginner-friendly lessons for robot simulation: Windows + WSL2 + ROS 2 Jazzy + Gazebo. Free tools only.

| Lesson | What you do |
|---|---|
| [Lesson 0](lesson-0/LESSON_0.md) | Install WSL (Ubuntu 24.04), ROS 2 Jazzy and Gazebo, and check they work |
| [Lesson 1](lesson-1/LESSON_1.md) | Write a talker and listener in Python (nodes and topics) |
| [Lesson 2](lesson-2/LESSON_2.md) | Drive a turtle with your own node (Twist and Pose) |
| [Lesson 3](lesson-3/LESSON_3.md) | Launch files and parameters |
| [Lesson 4](lesson-4/LESSON_4.md) | A differential-drive robot in Gazebo: drive it with `cmd_vel`, read `/odom` |
| [Lesson 5](lesson-5/LESSON_5.md) | A PID controller that follows waypoints and a line |
| [Lesson 6](lesson-6/LESSON_6.md) | Nav2: navigate a map with a lidar-equipped robot |
| [Lesson 7](lesson-7/LESSON_7.md) | Rewrite the follower in C++ (colcon, rclcpp) and compare |
| [Lesson 8](lesson-8/LESSON_8.md) | Train a reinforcement-learning driver (Stable-Baselines3) and compare it with the PID |
| [Lesson 9](lesson-9/LESSON_9.md) | A camera on the robot and an ONNX (YOLO) object detector node |
| [Lesson 10](lesson-10/LESSON_10.md) | Type a command, Gemini proposes a plan, a safety allow-list decides (capstone prototype) |
| [Lesson 11](lesson-11/LESSON_11.md) | Sim-to-real prep: domain randomisation, a ROS 2 robot driver with mock hardware, a priced parts list (ZAR) |
| [Lesson 12](lesson-12/LESSON_12.md) | Let a local language model (Ollama, OpenEvolve) evolve your PID follower, scored in headless Gazebo, with hard caps on time and GPU temperature |
| [Lesson 13](lesson-13/LESSON_13.md) | Stretch: what a vision-language-action model (SmolVLA) is, whether your PC could run it, and a toy of action chunks (explainer; the real run is in [BACKLOG.md](BACKLOG.md)) |
| [Lesson 14](lesson-14/LESSON_14.md) | Microcontroller basics in the free Wokwi web simulator (needs internet), a serial protocol, and how a board joins the ROS 2 driver (micro-ROS) |
| [Lesson 15](lesson-15/LESSON_15.md) | Say or type a command: a checked plan drives the simulated robot with Nav2. You write the plan checker and the stop rule |

Scripts were written without a Windows test machine; if something fails, open an issue with the error text.

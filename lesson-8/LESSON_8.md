# Lesson 8: Teach the robot to drive with reinforcement learning

By the end you will have trained a small neural network that drives the Lesson 4 robot to goal points, and compared it with the Lesson 5 PID follower on the same task, with a results table.
Time: about 2 hours. Cost: free. You need Lesson 5 finished (Lesson 4 for the Gazebo part). **No GPU is needed**: training takes under a minute on the CPU.

> **Honest note:** training, the comparison table and the ROS node (against the pretend robot from Lesson 5) are tested in CI on real ROS 2 Jazzy. The RL node was **not** run against Gazebo. The policy was trained on a perfect pretend robot, so wheel slip in Gazebo may make it behave worse than the table below. See "Common problems".

## Part 1: The ideas

In Lesson 5 *you* wrote the rule: "turn by `kp` times the angle error". In **reinforcement learning (RL)** you write no rule. You build a small game and let the computer find a rule by trial and error:

- **Environment**: the game. Here: a robot, a goal point, and the physics (`env.py`).
- **Observation**: what the player sees: how far the goal is, in which direction (as cos and sin of the angle), and the robot's last speed and turn rate. Five numbers.
- **Action**: what the player does: a forward speed and a turn rate, same limits as the PID (0.4 m/s, 1.5 rad/s).
- **Reward**: points after each step. More points for getting closer, a few lost for each step taken and for spinning. This is how you say what you want.
- **Policy**: the neural network that maps observation to action. Training changes its weights so the total reward goes up.
- **PPO** (Proximal Policy Optimization): the algorithm that does the changing, from the library **Stable-Baselines3 (SB3)**. It is a good default for small robots because it is stable and not fussy about settings.
- **Gymnasium**: the standard interface between environments and algorithms, so any algorithm can learn any game.

Why not train in Gazebo? Gazebo runs at about real time (one second of driving takes about one second). We need hundreds of thousands of steps. The pretend robot in `env.py` is a few lines of maths, so 150 000 steps take about 25 seconds.

## Part 2: Install (once)

Ubuntu 24.04 does not let you `pip install` into the system Python, so make a **virtual environment** (a private folder of packages). `--system-site-packages` keeps ROS (`rclpy`) visible inside it:

```bash
sudo apt install -y python3-venv python3-pip
python3 -m venv --system-site-packages ~/venv-rl
source ~/venv-rl/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r ~/sim-lessons/lesson-8/requirements.txt
```

Expected: a few minutes of downloading (the CPU-only PyTorch is about 200 MB; the normal one is several GB and wants a GPU). Your prompt now starts with `(venv-rl)`. Every new terminal needs `source ~/venv-rl/bin/activate` again, plus `source /opt/ros/jazzy/setup.bash` for ROS (Lesson 0 put that in `~/.bashrc`).

Check:

```bash
python3 -c "import stable_baselines3, gymnasium; print(stable_baselines3.__version__)"
```

Expected: a version number such as `2.9.2`.

## Part 3: Read the code

1. `env.py`: the game. `observe()` builds the five numbers, `step()` moves the robot and returns the reward, `reward_fn()` is the most important function of the lesson.
2. `train.py`: 10 lines that matter: make 4 copies of the environment, create `PPO('MlpPolicy', ...)`, call `model.learn(...)`, save.
3. `policy.py`: wraps a trained model so it has the same `update(x, y, yaw, dt)` as Lesson 5's `WaypointController`.
4. `compare.py`: runs both controllers on the same random starts and prints a table.
5. `rl_follower.py`: the Lesson 5 node with the policy as the brain.

## Part 4: Train

```bash
source ~/venv-rl/bin/activate
cd ~/sim-lessons && git pull
cd lesson-8
python3 train.py
```

Expected: a table printed every few seconds. Watch `ep_rew_mean` (average reward per episode): it starts negative or near zero and climbs to about 5 or more. At the end: `trained 150000 steps in 25 s` (more like 1 to 3 minutes on a slower CPU) and `saved .../models/ppo_goto.zip`.

A trained model (`models/ppo_goto.zip`, 145 KB) is already in the repo, so Part 5 works even before you train. Training again overwrites it with yours; random seeds make every run a little different. Use `--out models/mine` to keep both.

## Part 5: RL versus PID

```bash
python3 compare.py
```

Expected: a table like this (numbers differ a little on your PC):

| controller | finished | time (s) | path (m) | jerk (rad/s per step) |
|---|---|---|---|---|
| PID (Lesson 5) | 100% | 24.3 | 7.94 | 0.024 |
| RL (PPO) | 100% | 21.2 | 8.21 | 0.029 |

Both drive the same 4 m square from 20 random start poses. How to read it:

- **finished**: how many runs visited all four corners within 90 s.
- **time**: seconds for the whole square. RL is a little faster here (it was rewarded for every second saved).
- **path**: 8.00 m is perfect. RL drives a bit further than the ideal square; the PID is closer to it.
- **jerk**: average change of turn rate per step. Lower is smoother. PID is smoother: its rule is a smooth formula, the network is not.

The honest summary: RL found a slightly faster driver without us writing any control rule, but the PID is smoother, needs no training, and you can explain it in one sentence. RL becomes interesting when there is **no** easy formula (obstacles, other robots, tricky dynamics).

## Part 6: Run the policy in ROS

With the pretend robot (no Gazebo):

```bash
python3 ../lesson-5/fake_robot.py &
python3 rl_follower.py
```

Expected: `loading policy .../ppo_goto.zip`, then `reached waypoint 1 of 4 at x=1.9x y=0.0x` and so on, ending with `all waypoints done, stopping`. (`fg` then `Ctrl+C` stops the first one, then `Ctrl+C` the second.)

With Gazebo (needs Lesson 4):

```bash
ros2 launch rl_follow.launch.py
```

Expected: the same as Lesson 5 Part 4, with the RL brain driving. Use another model with `--ros-args -p model:=/home/you/mine.zip`.

## Common problems

1. **`ModuleNotFoundError: stable_baselines3`**: you forgot `source ~/venv-rl/bin/activate` in this terminal.
2. **`ModuleNotFoundError: rclpy`**: the venv was made without `--system-site-packages`. Delete `~/venv-rl` and redo Part 2.
3. **Training reward does not climb**: very unusual at these settings. Run `python3 train.py --seed 1`. If still bad, you changed `reward_fn`: see the exercise.
4. **In Gazebo the RL robot circles or overshoots, but the PID does not**: normal and educational. The network never saw wheel slip or delay. Fix ideas: add random noise to the robot in `env.py` (`step`) and retrain. This is called domain randomization.
5. **Very slow training**: check you installed the CPU PyTorch from Part 2 and that `device='cpu'` is in `train.py`. Tiny networks are slower on a GPU.

## What next

Lesson 9 gives the robot eyes: a camera and an object detector.

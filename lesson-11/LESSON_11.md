# Lesson 11: Getting ready for a real robot (sim-to-real)

By the end you will know why a policy that is perfect in simulation can fail on a real car, you will have trained one on randomly imperfect robots, you will have a ROS 2 driver that makes a real (or pretend) robot look exactly like the Lesson 4 robot, and you will have a priced shopping list in rand. **You do not buy anything in this lesson.**
Time: about 3 hours. Cost: free. You need Lessons 5 and 8 finished.

> **Honest note:** the randomised training, the driver maths, the watchdog and speed limit, and the driver running in real ROS 2 with a *simulated* robot (including driving it with the Lesson 5 PID and the Lesson 8 / 11 policies) are tested in CI. The **real motors, encoders and GPIO** were never run: there is no robot. `GpioHardware` is tested only against gpiozero's fake pins. And in my own results, domain randomisation made **almost no difference** on this simple task (Part 3). I report that as it is.

## Part 1: The reality gap

A simulator is a model. The real robot differs in ways nobody wrote down:

| Real world | In Lesson 8's simulation |
|---|---|
| The motors differ: one is 20% weaker | both motors perfect |
| The wheels slip, the caster drags | no slip |
| The robot is heavier with a battery and a camera: slower to speed up | instant response |
| The command takes time to arrive (loop rate, USB, Wi-Fi) | zero delay |
| The position estimate (encoders, camera) is noisy | exact |

A policy trained only in the perfect world has never seen any of this. **Domain randomisation** fixes the idea at the root: during training, change these numbers at random in every episode, so the policy must work for *all* of them, which makes it more likely to work for the real one.

## Part 2: Read the code

1. `physics.py`: `Physics` (the imperfections), `sample_physics(rng, strength)` (draw a random robot; `strength` 0 = perfect, 1 = realistic, 2 = harsh), and the wheel maths. The ranges are guesses at a cheap car; **measure yours** (Part 5) and change them.
2. `env_dr.py`: the Lesson 8 environment with those imperfections: motor gains, a lag (heavier = slower to respond), a delay line, slip and turn scrub, noise on what the policy *sees* (not on where the robot really is), and a random spawn position. Same observations and rewards as Lesson 8, so Lesson 8's model can be tested here.
3. `train_dr.py`, `compare_dr.py`: train with randomisation, and the before/after table.
4. `driver/`: `diffdrive.py` (maths, no ROS), `hardware.py` (the interface and two backends), `robot_driver.py` (the ROS 2 node), `check_driver.py` (a test you run against it).

## Part 3: Train and compare

```bash
source ~/venv-rl/bin/activate        # the Lesson 8 environment (Lesson 8 Part 2)
cd ~/sim-lessons && git pull
cd lesson-11
pip install -r requirements.txt
python3 -m unittest discover tests
python3 train_dr.py                  # about a minute; --strength 0 = Lesson 8's training
python3 compare_dr.py
```

Expected: `Ran 26 tests ... OK`, a training log ending in `saved .../models/ppo_dr.zip` (a trained model is already in the repo), and a table like this (numbers differ a little on your PC):

| policy | perfect robot | realistic robots (1x) | harsh robots (2x) |
|---|---|---|---|
| L8 policy (perfect robot only) | 100% in 6.1 s | 98% in 9.1 s | 61% in 10.9 s |
| L11 policy (randomised robots) | 100% in 6.1 s | 98% in 9.1 s | 62% in 10.6 s |

Each cell: the share of episodes that reached the goal within 20 s, and the average time of those that did. 40 random test robots times 8 episodes, drawn with a seed the training never uses. Below it `compare_dr.py` prints a second table for Lesson 5's task (follow four waypoints round a 1 m square) on 30 realistic robots, adding the PID follower:

| controller | finished the square | average time |
|---|---|---|
| PID (Lesson 5) | 100% | 18.3 s |
| L8 policy (perfect robot only) | 100% | 14.9 s |
| L11 policy (randomised robots) | 100% | 15.9 s |

**What this table says (and does not):**

- Imperfect robots are **much** harder than the perfect one: 100% falls to 98% and then 61%, and trips take longer. The reality gap is real.
- Randomised training gave **no meaningful gain here**: 98 versus 98, 62 versus 61 (the difference is within the noise of 320 episodes). The Lesson 8 policy was already robust, because "reach this point within 20 s" is an easy task: arriving counts the moment it touches the goal circle, and the failures I looked at were physical limits (a robot whose turn is scrubbed to a fraction cannot turn fast enough, and this policy never reverses), which no steering policy can fix.
- Both policies beat the PID on time on the square, and all three finish every time. The randomised policy is a little slower than the Lesson 8 one (it learned to be careful), which is the usual price of robustness.
- Domain randomisation pays off on **harder tasks**: stopping precisely, following a path, balancing, anything where the delay or a weak motor changes what the right action is. When you move on to those, this is the tool. The right habit: build the randomised environment, measure, and let the table decide, not the theory.
- The best fix for a failing real robot is usually in the hardware: even motors, a caster with low friction, a lighter battery.

## Part 4: The driver

The driver makes a real robot look like the simulated one: it listens to `/cmd_vel` and publishes `/odom` and the `odom` -> `base_footprint` transform, so Lessons 5, 6, 7, 8 and 10 run on it unchanged.

```bash
cd ~/sim-lessons/lesson-11/driver
python3 robot_driver.py                     # terminal 1: mock (simulated) hardware
python3 check_driver.py                     # terminal 2
```

Expected: terminal 1 `robot_driver ready (mock hardware), cmd_timeout 0.5 s`; terminal 2 `driving at 0.2 m/s for 2 s: moved 0.40 m, odom rate 50 Hz`, `1.5 s after the last command, the robot rolled 0.0 cm more in 1 s`, `asked for 5 m/s, drove at 0.40 m/s`, `PASS`. Stop it with Ctrl+C in terminal 1; the line `no /cmd_vel for too long: wheels stopped` appears when you stop sending commands.

Now drive it with an earlier lesson. Terminal 1: `python3 robot_driver.py`; terminal 2:

```bash
python3 ~/sim-lessons/lesson-5/follow_waypoints.py --ros-args --params-file ~/sim-lessons/lesson-5/params.yaml
python3 ~/sim-lessons/lesson-8/rl_follower.py --ros-args -p model:=$HOME/sim-lessons/lesson-11/models/ppo_dr.zip   # or the RL policy
```

Expected: `reached waypoint 1 of 4 ...` and `all waypoints done, stopping`. Try an imperfect robot: `python3 robot_driver.py --ros-args -p mock_profile:=mild` (half-strength imperfections), `realistic` or `harsh`, and watch the same follower struggle or cope.

**A failure worth understanding.** With `mock_profile:=realistic` (a fixed random robot whose left motor is 34% weaker than its right one, with a 0.15 m wheel base like the real car) the RL followers **circle round the first waypoint forever** while the PID follower still arrives. The policy keeps commanding its maximum turn, but this robot can only turn at about half that rate at its speed, so its turning circle (about 0.3 m) is larger than the 0.1 m arrival tolerance and it orbits the point. The PID slows down as it gets close, which shrinks the circle. Fixes: slow down near the goal (the reward in Lesson 8 could pay for low speed near the goal), a per-wheel speed control loop in the driver (a PID per wheel from the encoder ticks: Lesson 5 again), or a bigger tolerance. Randomisation alone did not fix it, because the training task never needed the policy to slow down.

Safety built into `robot_driver.py`, each one tested:

- **Watchdog**: no `/cmd_vel` for `cmd_timeout` (0.5 s) means wheels stop. A crashed program or dropped Wi-Fi must never leave a car rolling.
- **Clamping**: speeds are limited to `max_linear` and `max_angular`; NaN or infinity becomes a stop.
- **Stop on exit**: `hw.close()` runs in a `finally`, even after an error.
- **Odometry from encoders**, not from commands: it reports what the wheels did, not what you asked.

### The hardware interface

`hardware.py` has one class with four methods (`set_wheel_speeds`, `read_ticks`, `stop`, `close`), and two implementations:

- `MockHardware`: simulated motors and encoders with the same imperfections as the training environment (motor gains, lag, delay) and whole-tick quantisation like a real encoder. This is what CI and the simulator use.
- `GpioHardware`: a Raspberry Pi, an L298N driver and slot-sensor encoders through `gpiozero` (`Motor`, `DigitalInputDevice`). Pin numbers are in `pins_pi.yaml`.

Because the ROS node only sees the interface, **moving to the real robot changes one parameter** (`backend:=gpio`), nothing else.

## Part 5: The parts, and what to measure

Read `PARTS_LIST.md`: a priced list in rand (with date and source for every price), why the L298N, what the Pi needs for ROS 2 Jazzy (Ubuntu Server 24.04, `ros-jazzy-ros-base`), and a wiring table. Cheapest real robot: about R3,300 to R3,800, of which the Raspberry Pi is about R2,700. **Do not buy yet**; finish reading, and decide whether the simulator already teaches you what you need.

If you build it, before trusting any policy, measure and write the numbers into `params_pi.yaml` and into the `Physics` ranges in `physics.py`:

1. **Wheel diameter and wheel separation**: a ruler. Put in metres. The training physics assumes the Lesson 4 robot's 0.34 m between the wheels; your car is probably 0.12 to 0.16 m. Turning is much more sensitive to unequal motors on a narrow car, so set `wheel_separation` in `Physics` (`physics.py`) and retrain.
2. **Max wheel speed** (`max_wheel_speed`): lift the robot, full power for 10 s, count encoder ticks, divide.
3. **Motor mismatch**: send the same command to both, lift it, compare the tick counts. That is your `gain_left` / `gain_right` range.
4. **Delay**: send a command, record the time until `/odom` shows motion (`ros2 topic echo /odom` with a timestamp). Divide by 0.05 s for `latency_steps`.
5. **Position noise**: let it sit still for a minute and look at how `/odom` creeps (it should not at all, so noise is mostly from slip when driving: compare 2 m driven with a tape measure).

Then retrain with ranges that **contain** your measurements, and test on the mock with `mock_profile` before the real floor. First real run: wheels off the ground, then on the floor with a hand on the power switch and `max_linear` set to 0.15.

## Part 6: What next

Real robots drift (no sensor sees the room), so the next step is a lidar (about R500 and up) and Lesson 6's Nav2 on the real car, plus a small test: drive 2 m and compare with a tape measure. If the policy wins there, you have crossed the gap.

## Common problems

1. **`ModuleNotFoundError: gpiozero`** when running the unit tests: `pip install gpiozero` in the venv. The GPIO tests skip without it.
2. **`ModuleNotFoundError: rclpy`** in the venv: it was made without `--system-site-packages` (Lesson 8 Part 2).
3. **`check_driver.py` says `FAILED: no /odom`**: the driver is not running, or another `ROS_DOMAIN_ID`.
4. **The robot drifts to one side on the real car**: the motors differ. Measure `gain_left` and `gain_right` (Part 5) and compensate in `GpioHardware.set_wheel_speeds`, or add a closed-loop wheel speed controller (a PID per wheel from the encoder ticks: exactly Lesson 5).
5. **The motors only whine at low speed**: static friction. `min_duty` in `GpioHardware` (0.35) skips that dead zone; raise it a little.

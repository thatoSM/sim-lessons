# Lesson 11 exercise: write the randomiser

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

Domain randomisation means: during training, give the robot **different "real world" numbers every episode** (weak motors, delay, sensor noise) so the policy cannot depend on any one of them. Three parts of `sample_physics` are missing: the motors, the delay, the sensor noise.

## Steps

1. Open `exercise/randomise.py`. It has three `TODO` comments. Read `physics.py` first: `Physics` lists every knob, and `spread()` shrinks every random offset by `strength`, so `strength=0` gives the perfect robot of Lesson 8.
2. Check your work **without ROS or Gazebo**:

```bash
source ~/venv-rl/bin/activate
cd ~/sim-lessons/lesson-11
python3 check_exercise.py
```

Expected at first: `NOT YET:` with the three problems listed. When done: `ok: gains 0.65 to 1.35, delays 0 to 6 steps ...` and `PASS`.

3. Make it real: copy your `sample_physics` over the one in `physics.py` (or just see that it is the same), then retrain with `python3 train_dr.py` and compare with `python3 compare_dr.py`.
4. Experiment: set the latency range to `spread(0, 20)` (1 second of delay!). Retrain with `--strength 1`. What happens to `compare_dr.py`? Why does a policy trained on a mild robot fail so badly on a robot with this much delay, and could any policy handle it? (Hint: it only knows its own last command.)

## Stuck?

- `rng.uniform(low, high)` gives one random number; `spread(low, high)` already multiplies it by `strength`.
- `latency_steps` must be a whole number: wrap in `int(round(...))`.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/randomise.py`.

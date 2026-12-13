# Lesson 8 exercise: write the reward

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

In reinforcement learning the robot is not told *how* to drive. You only write a **reward**: a number it gets after every step. Your job is to fill in `reward_fn` so that the robot learns to reach goals quickly and smoothly.

## Steps

1. Open `exercise/reward.py`. It has three `TODO` comments inside `reward_fn`.
2. Check your work **without ROS or Gazebo**:

```bash
source ~/venv-rl/bin/activate
cd ~/sim-lessons/lesson-8
python3 check_exercise.py
```

Expected at first: `NOT YET:` and a list of what is wrong. When the reward is sensible the script trains a robot with it for about 15 seconds and prints something like `reached the goal in 100% of 30 random episodes (need 80%)` and `PASS`.

3. Experiment. Change TODO 3 to `0.5 * abs(w)` and run again. A big spin cost makes the robot afraid of turning: does it still reach its goals? Then set the progress multiplier to `1.0` instead of `10.0` and see what happens.

## Stuck?

- Progress is `old_dist - new_dist`. It is positive when the robot got closer.
- The per-step cost and the spin cost are subtracted, so use `-` not `+`.
- Training is random, so a result that is close to 80% can pass one time and fail the next. Run it twice before you decide.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/reward.py`.

# Lesson 12 exercise: write the fitness function

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

Evolution chases whatever your score rewards. Write a score for one run from five numbers, so that it rewards what we want and **cannot be cheated** by skipping waypoints.

## Steps

1. Open `exercise/fitness.py`. It has three `TODO` comments inside `fitness()`.
2. Check your work (no ROS, no model, no GPU):

```bash
cd ~/sim-lessons/lesson-12
python3 check_exercise.py
```

Expected at first: several `NOT YET: ...` lines. When you are done: `PASS`.

3. Think about it: the checker contains the line "reaching ALL waypoints, even slowly and wobbly, must beat skipping one". Why is that rule there? What would evolution learn to do if speed points were given even when waypoints are skipped?

## Stuck?

The solution is in `solution_try_first_before_opening/fitness.py`. Read one TODO's answer at a time.

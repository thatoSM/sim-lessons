# Lesson 9 exercise: is something in my way?

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

The detector tells you *what* it sees and *where in the picture*. A robot needs a decision. Write `object_ahead`: it returns `True` when a wanted object (a `person`, say) is in the **middle third** of the picture, which means straight ahead of the robot.

## Steps

1. Open `exercise/safety.py`. It has three `TODO` comments.
2. Check your work **without ROS or Gazebo**:

```bash
cd ~/sim-lessons/lesson-9
python3 check_exercise.py
```

Expected at first: a list of `ok` and `FAIL` lines, and `NOT YET: 2 of 7 cases wrong`. When done: `PASS`.

3. Think (no code needed): in Lesson 10 a rule like this will be one of the **safety checks** before the robot is allowed to move. What other cases should it handle? (A person very close but at the edge of the picture? A very big box?)

## Stuck?

- A detection has `x1` and `x2`: the left and right edges of its box. The centre is their average.
- Use `continue` inside the loop to skip a detection you do not care about.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/safety.py`.

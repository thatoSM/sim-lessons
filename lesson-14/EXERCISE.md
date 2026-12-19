# Lesson 14 exercise: slow down smoothly near an obstacle

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

The board stops forward driving below 15 cm: a hard stop, which is jerky. Make it slow down in a straight line instead: full speed at 40 cm or more, zero at 15 cm or less, reversing always allowed.

## Steps

1. Open `exercise/reflex.py`. It has three `TODO` comments in `limit_speed`.
2. Check your work (plain Python, no board):

```bash
cd ~/sim-lessons/lesson-14
python3 check_exercise.py
```

Expected at first: several `NOT YET` lines. When done: `PASS`.

3. **In Wokwi** (needs internet): in the sketch, find the line `if (rangeCm < STOP_CM && (target[0] > 0 || target[1] > 0)) stopNow();` and replace it with the same idea in C++: scale `target[i]` by `(rangeCm - STOP_CM) / (SLOW_CM - STOP_CM)` when `rangeCm` is between the two numbers. Hint: use `float`, and keep a separate "wanted" speed from the "allowed" speed, otherwise you slow down every loop and never speed up again. (This step is not checked by CI.)

## Stuck?

`solution_try_first_before_opening/reflex.py` (the Python part).

# Lesson 13 exercise: when to ask for the next chunk

**Try this yourself first.** Give it at least 10 minutes before you look at the solution.

## Goal

In `vla_toy.py` the robot asks a (pretend) model for chunks of 10 actions. Write the rule `should_request(queue_len, in_flight, threshold)` that says "send a request now". With `threshold = 0` the robot waits (synchronous); with `threshold = 5` it asks early (asynchronous).

## Steps

1. Open `exercise/chunking.py`. One `TODO`.
2. Run the checker (no ROS, no model):

```bash
cd ~/sim-lessons/lesson-13
python3 check_exercise.py
```

Expected at first: several `NOT YET:` lines (a robot that never asks never moves). When done: `PASS` and two lines like `sync : arrived=True in 5.7 s` and `async: arrived=True in 4.0 s`.

3. Think about it: what goes wrong if you drop the "no request already in flight" condition? Try it and watch the numbers.

## Stuck?

`solution_try_first_before_opening/chunking.py` is two lines.

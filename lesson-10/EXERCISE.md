# Lesson 10 exercise: add a new action to the allow-list

**Try this yourself first.** Give it at least 20 minutes before you look at the solution.

## Goal

The robot can `go_to`, `stop`, `rotate` and `patrol`. Add a fifth action, `wait(seconds)`: stay where you are for a while, then carry on. This is exactly how you will add real capabilities for your capstone (`pick_up`, `say`, `follow_line`), and every new action has two parts: **permission** (what values are allowed) and **behaviour** (what the robot does).

## Steps

1. Open `exercise/wait_action.py`. It has two `TODO` comments:
   - TODO 1: the allow-list entry `WAIT_SPEC` (permission): one number called `seconds`, from 0 to 30.
   - TODO 2: `run_wait` (behaviour): call `robot.wait(...)`.
2. Check your work **without ROS or Gazebo**:

```bash
cd ~/sim-lessons/lesson-10
python3 check_exercise.py
```

Expected at first: several `FAIL` lines and `NOT YET: 5 checks failed`. When done: ten `ok` lines and `PASS`. It tests the dangerous cases too: 500 seconds, a negative number, the text `"5"`, `True`, an extra made-up parameter, a missing `seconds`.

3. Make it real: open `allowlist.py` and `executor.py`, and add your entry to `ACTIONS` and your handler to `HANDLERS`. Run `python3 -m unittest discover tests` (all still pass? the test about declarations compares the model's function list with `ACTIONS`). Then, with a key, `python3 commander.py --dry-run` and type: `go to the lab, wait 10 seconds, then come home`. Gemini now knows about `wait` because the function list it sees is generated from `ACTIONS`.

## Stuck?

- Copy the shape of the `rotate` entry in `allowlist.py`: `{'type': 'number', 'min': ..., 'max': ..., 'required': True}`.
- `run_wait` is one line: `return robot.wait(args['seconds'])`.
- Still stuck after 20 minutes: open `solution_try_first_before_opening/wait_action.py`.

## Think about it

Which limit would you put on `wait` if the robot was **charging** while it waited? What if it waited in a doorway?

# Lesson 15 exercises: the two safety pieces

Everything else is written for you. These two are yours, because they are the reason the robot is safe.
Until both pass, the robot will not move with your code. Give each at least 20 minutes before opening
`solution_try_first_before_opening/`.

Check your work (no ROS needed):

```bash
cd ~/sim-lessons/lesson-15
python3 check_exercise.py
```

## Exercise 1: the plan checker (`exercise/checker.py`)

Write `check(plan)`. It returns `(True, '')` only if **every** step is allowed, otherwise `(False, 'why')`.
The rules are data in `actions.py`: the five actions, each argument's type and limits, `MAX_STEPS`.

Hints, in order. Read one, try, then read the next.

1. Think "refuse unless I am sure", not "allow unless I spot something bad".
2. Check the outside first: is it a list, is it empty, is it too long? Then loop over the steps.
3. A step's keys must be exactly `action` and `args`. The argument names must be exactly the ones in the table.
4. In Python `True` counts as a number, and `float('nan')` fails every comparison in surprising ways. `math.isfinite` helps.
5. For `say`, look up what `str.isprintable()` does.

## Exercise 2: the stop rule (`exercise/stop_rule.py`)

Write `is_stop(text)` and `StopGate`.

Hints:

1. `is_stop` must work with no internet and no AI: lower-case the text, remove punctuation, look for whole words.
2. An empty line is a stop. So are "wait here", "cancel that" and the draft Sesotho "ema".
3. The hard part: you say "go to the kitchen", the AI takes 3 seconds, and after 1 second you say "stop".
   What must happen when the AI's answer arrives? A single number that goes up at every stop solves it.
4. Two threads use the gate at once. Look up `threading.Lock`.

## Then run it for real

```bash
python3 commander.py
```

## Think about it

Why does stop not latch here (the robot obeys your next command without "continue")? When would a real robot need a latch?

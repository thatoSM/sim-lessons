# Lesson 1 exercise: the shouter

**Try this yourself first.** Give it at least 20 minutes before you look at the solution. Getting stuck is how you learn.

## Goal

Write a node called `shouter` that:

1. listens to the `/chatter` topic (the talker's messages), and
2. publishes the same text in CAPITAL LETTERS on a new topic `/shout`.

## Steps

1. Open `exercise/shouter.py`. It has three `TODO` comments.
2. Fill them in. `talker.py` and `listener.py` show you how to publish and subscribe.
3. Test it, using three Ubuntu windows (each needs `cd ~/sim-lessons/lesson-1` first):

```bash
python3 talker.py                        # window 1
python3 exercise/shouter.py              # window 2
ros2 topic echo /shout                   # window 3
```

Expected in window 3, one block per second:

```
data: HELLO FROM PYTHON: 4
---
```

## Stuck?

- `AttributeError: 'NoneType' object has no attribute 'publish'`: you have not done TODO 1 yet.
- Nothing appears in window 3: check `ros2 topic list`. Is `/shout` there? Is the talker running?
- Still stuck after 20 minutes: open `solution_try_first_before_opening/shouter.py`.

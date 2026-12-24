# Lesson 15: say it, and the robot does it (safely)

You say or type a command. It becomes a small **plan**, the plan is **checked**, and a simulated robot carries
it out with Nav2 in Gazebo.

```
you --> stop? --yes--> everything older is cancelled (no AI, no internet)
         |no
         v
      one of the 30 commands? --> AI (Gemini) --> simple rules if the AI is down
         v
      PLAN --> your checker --> Nav2 / turn --> simulated robot
```

The AI never controls the motors. It can only pick from five actions: **go to a named place, stop, turn, come
back, say something** (`actions.py`). Places: home, kitchen, bedroom, lounge, bathroom, garage.

## What the 30 commands do

| Commands | What happens |
|---|---|
| turn left / right / around / ninety degrees (c05-c09) | turns |
| go to the kitchen, bedroom, lounge, bathroom, garage (c16-c20), go home (c25) | drives there with Nav2 |
| come here (c21), go back to the start (c24) | comes back to where it started |
| stop, stop right now, wait here, stop following me, cancel that (c10-c12, c23, c30) | stops at once |
| continue (c13) | finishes the drive that was stopped |
| move forward / backward (c01-c04), faster, slower, follow me, yes, no, what is in front, battery | only answers in words: none of the five actions can do these |

**Sesotho is a DRAFT.** No first-language speaker has checked the phrases in `commands.json`. They are ignored
unless you add `--sesotho-draft` (typing only: the speech-to-text here is English). "ema" always stops.

## Before you start

Lessons 0 and 6 work on your PC. Close Jarvis and any game while you do this lesson.

## Part 1: get the lesson (Ubuntu window)

```bash
cd ~/sim-lessons && git pull
cd lesson-15
python3 -m venv --system-site-packages ~/voice-venv
source ~/voice-venv/bin/activate
pip install -r requirements.txt
```

Optional, for the AI (free key from https://aistudio.google.com): `nano .env`, type one line
`GEMINI_API_KEY=your-key`, then Ctrl+O, Enter, Ctrl+X. Without a key the simple rules do everything.

## Part 2: watch it think, without a robot

```bash
python3 commander.py --solution --dry-run
```

Type `go to the kitchen`, then `turn around`, then `move forward`, then `go to mars`. Ctrl+C to quit.

## Part 3: the simulated robot

Ubuntu window 1:

```bash
cd ~/sim-lessons
ros2 launch lesson-15/sim.launch.py
```

Ubuntu window 2:

```bash
cd ~/sim-lessons/lesson-15
source ~/voice-venv/bin/activate
python3 commander.py --solution --listen
```

Type `go to the kitchen`. While it drives, **just press Enter**: it stops. Type `continue`.

`--solution` uses the finished safety files. Do the [exercises](EXERCISE.md), then run it without `--solution`.

## Part 4: talk to it (Windows PowerShell)

The microphone is on Windows, so the listening program runs there. You need Git and Python 3.12 on Windows
(Jarvis already uses them).

```powershell
cd $env:USERPROFILE
git clone https://github.com/thatoSM/sim-lessons
cd sim-lessons\lesson-15
py -3.12 -m venv .venv-win
.\.venv-win\Scripts\python.exe -m pip install -r requirements-windows.txt
.\.venv-win\Scripts\python.exe voice_windows.py
```

Stay quiet for 2 seconds, then say "go to the bedroom". To stop: **press Enter in that window** (instant), or
say "stop" (about 1 second, because the speech must be turned into text first).

If it cannot reach the robot, check that Ubuntu window 2 is running with `--listen`.

## Graphics memory (GTX 1660 SUPER, 6 GB)

- Speech-to-text runs on the CPU: 0 MB of graphics memory.
- The AI runs on Google's servers: 0 MB.
- Only the Gazebo window and its laser scanner use the graphics card. To use less:
  `ros2 launch lesson-15/sim.launch.py gui:=false` (no window; watch the Ubuntu window 2 messages).

Check it while driving, in PowerShell:

```powershell
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
```

## What "stop" can and cannot do

It cancels the drive and sends zero speed within a fraction of a second of the text arriving. An answer the AI
sends late can never move the robot. It is still **software**: a real robot also needs a physical
emergency-stop button and a speed limit in the motor driver.

## Common problems

| Problem | Fix |
|---|---|
| "Your stop rule is not finished" | Do the exercise, or add `--solution` |
| Stuck on "Waiting for Nav2" | Start window 1 first; it can take a minute |
| The robot never arrives, lidar errors in window 1 | See "Common problems" in [Lesson 6](../lesson-6/LESSON_6.md) |
| It hears nothing, or hears noise | `voice_windows.py --test` shows what it hears; check the Windows microphone |
| "The AI is down" | Fine: the rules take over. Check the key or the internet if you want the AI |

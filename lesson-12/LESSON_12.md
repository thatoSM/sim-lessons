# Lesson 12: Let a language model evolve your PID follower (OpenEvolve, on your own PC)

By the end you will have run a loop where a small local language model (`llama3.2:3b` in Ollama) proposes changes to the Lesson 5 waypoint follower, a simulator scores every change, and the best program is kept. You will also have run the real **OpenEvolve** tool on the same job, and written the scoring function yourself.
Time: about 2 hours. Cost: free (no API, no download: you already have Ollama and `llama3.2:3b`). You need Lesson 5 (and Lesson 4 for the Gazebo part).

> **Honest note:** CI tests every part except the real model: the loop with a mock model, the real OpenEvolve program against a fake local model server, the scorer in ROS 2 against the pretend robot, and headless Gazebo. What CI could **not** do is run `llama3.2:3b`. A 3-billion-parameter model is weak at writing code, so expect most of its answers to be rejected or no better than the start. That is normal and part of the lesson. Your first real run is the first time anyone sees what it does.

## Part 1: The ideas

**Evolutionary code search** (the idea behind Google's AlphaEvolve and the open-source **OpenEvolve**) is a loop:

1. Keep a small collection of programs, each with a **score**.
2. Pick a good one (the *parent*) and ask a language model: "make this better".
3. Run the new program in a simulator and **measure** it. The model's opinion does not count, only the number.
4. Keep it if it is good. Repeat.

The model is a source of *ideas*; the simulator is the *judge*. This only works when the judge is honest, which is why most of this lesson is about the score, the limits and the safety rails.

| Piece | File | Who writes it |
|---|---|---|
| The program that evolves (only the part between `EVOLVE-BLOCK-START` and `END`) | `follower.py` | you start it, the model changes it |
| The judge: score from 0 to 100 | `metrics.py` | **you**, never shown to the model |
| The pretend robot with slow, delayed motors | `robot_sim.py` | you |
| The same judge inside ROS 2 (Gazebo, headless) | `score_ros.py` | you |
| The loop | `evolve.py` | you |
| Safety rails: code checks, time cap, GPU temperature | `guard.py`, `capped_run.py` | you |
| Talks to Ollama | `ollama_client.py` | you |

**The score** (`metrics.py`): 50 points for reaching the waypoints in order, 35 for finishing fast (ideal time divided by your time), 15 for driving straight. The last two only count if *every* waypoint was reached. Two details matter:

- The **scorer** decides when a waypoint is reached, from the robot's real position. A program that just returns "reached = True" scores 0 (there is a test for that). Evolution *will* find any cheat you leave open.
- Speed and turn commands are **clamped** to 0.4 m/s and 1.5 rad/s by the scorer, so no evolved program can ask for 100 m/s.

**The pretend robot is deliberately bad.** Lesson 5's perfect robot leaves nothing to improve (the starting follower scores 94). `robot_sim.py` adds a 0.4 s delay between command and motor, motors that take 0.6 s to reach the commanded speed, and a little heading noise (fixed seeds, so the same program always gets the same score). Now the starting follower scores about **86.6** and there is something to find.

## Part 2: Keep your PC safe (read this before running anything)

Your GTX 1660 SUPER sits in an airflow-limited case and `C:` has little free space. So the lesson has hard limits you cannot turn off from the command line:

| Limit | Default | Hard maximum | What happens |
|---|---|---|---|
| Iterations (model calls) | 12 | 40 | the run stops and saves the best program |
| Wall-clock time | 20 minutes | 60 minutes | same |
| GPU temperature | | pause at 80 °C, resume below 74 °C | still hot after 5 minutes: the run stops |
| Model size | `llama3.2:3b` | the project rule is nothing over 4B | |
| Model stays in VRAM | 60 s after the last request (`keep_alive`) | | the GPU is free again a minute after the run |
| Rest between iterations | 3 s | | |
| Disk | writes only into `lesson-12/out/` (a few hundred KB) | | delete the folder any time |

The temperature check uses `nvidia-smi`, which exists inside WSL2 when your Windows NVIDIA driver is installed. If it cannot be found, the program says so once and the 80 °C check is **off**; keep the caps small and listen to the fans.

What the model's code may do: the loop rejects any code with `import`, `open`, `eval`, `exec`, `os`, `sys`, `subprocess`, double-underscore tricks, or more than 150 lines, **before** running it. This catches a small model's silly mistakes; it is **not** a security sandbox. The real protections are that candidates run in a **separate process with a time limit** (an infinite loop scores 0 and is killed) and that you only run this on your own PC. Never point this at code from the internet.

## Part 3: Read the code

1. `follower.py`: the Lesson 5 controller in one file. Find the two marker comments.
2. `metrics.py` and `robot_sim.py`: the judge and the pretend robot. About 100 lines together.
3. `guard.py`: `check_block` (what code may contain), `Budget` (the caps), `Cooler` (the temperature check).
4. `evolve.py`: `evolve()` is the loop; `build_prompt()` is exactly what the model sees (the current code, its score, ideal numbers, the last five outcomes). `MockLLM` is a fake model for testing.
5. `ollama_client.py`: 30 lines of standard-library HTTP. We use Ollama's own `/api/chat` because only it accepts `keep_alive`.

## Part 4: Run it without any model (2 minutes, no GPU)

```bash
cd ~/sim-lessons && git pull
cd lesson-12
python3 -m unittest discover tests
python3 evolve.py --llm mock --iterations 8 --pause 0
```

Expected: `Ran 33 tests ... OK`, then lines like the ones below. The mock model's first two answers are deliberately bad, to show the rejection rules working (your exact numbers may differ by a little):

```
start: score 86.588  (30.68 s, 8.73 m)
[ 1] rejected: imports are not allowed (math is already imported)
[ 2] rejected: syntax error: invalid syntax (line 1)
[ 3] score 85.629
[ 4] score 90.613  <- new best
...
stopped: reached the iteration cap (8)
score 86.588 -> 90.613 in 8 iterations
```

Everything it did is in `out/evolve_log.jsonl`, and the winner is `out/best_follower.py`. Open the winner next to `follower.py` and compare: the mock only nudges numbers, so you will see changed `kp` and `kd`.

## Part 5: Run it with the real model

1. Check Ollama and the model (PowerShell on Windows, one time):

```powershell
ollama list
```

Expected: a line starting `llama3.2:3b`. Then make sure it unloads quickly: Ollama's tray icon, Quit, then in the same PowerShell window:

```powershell
$env:OLLAMA_KEEP_ALIVE = "60s"; ollama serve
```

(Leave this window open. `evolve.py` also sends `keep_alive: 60s` itself; this setting is for the OpenEvolve route in Part 7.)

2. Run the evolution. Choose where:

   - **Windows PowerShell, no WSL needed** (simplest, plain pretend robot only): in `C:\...\sim-lessons\lesson-12` run `py evolve.py --backend plain`.
   - **WSL**: needs WSL to reach Ollama on Windows. With the default WSL networking `localhost` inside WSL is *not* Windows. Easiest fix (Windows 11 22H2 or newer): put `[wsl2]` and `networkingMode=mirrored` on two lines in `%UserProfile%\.wslconfig`, run `wsl --shutdown` in PowerShell, open Ubuntu again. Then `curl http://localhost:11434` prints `Ollama is running`. (Do **not** install a second copy of Ollama and models in WSL: that is a multi-GB download for nothing.)

```bash
cd ~/sim-lessons/lesson-12
python3 evolve.py --backend plain
```

Expected: `GPU: 5x C, ... MiB VRAM used (pauses at 80 C)`, the starting score, then one line per iteration (`rejected: ...`, `crashed: ...` or `score ...`). It stops by itself after 12 iterations or 20 minutes. A first iteration takes about 10 to 40 seconds because the model must load.

If it prints `model problem: cannot use Ollama ...`, Ollama is not running or not reachable (see above); nothing was harmed.

3. Watch the temperature in a second window while it runs: `nvidia-smi --query-gpu=temperature.gpu,memory.used --format=csv -l 5` (stop it with Ctrl+C).

## Part 6: Score in Gazebo, headless

The pretend robot is fast but it is *your* model of a robot. Lesson 4's Gazebo robot has real physics. Same score, different judge:

Window 1 (no Gazebo window opens; `-s` means "server only"):

```bash
cd ~/sim-lessons/lesson-4
ros2 launch sim.launch.py headless:=true
```

Window 2:

```bash
cd ~/sim-lessons/lesson-12
python3 score.py follower.py --backend ros --route short
```

Expected: one line of JSON like `{"score": ..., "reached": 2, "of": 2, ...}` after roughly 10 to 30 seconds (the `short` route is a 1 m by 1 m dogleg). `"timed_out": true` means it hit the 120 s real-time limit (`--wall-limit`).

Run the evolution against Gazebo (each iteration now takes a real simulation; keep the caps):

```bash
python3 evolve.py --backend ros --iterations 8 --minutes 20
```

Then check the winner **again** in Gazebo on its own: `python3 score.py out/best_follower.py --backend ros --route short`. A program evolved on the pretend robot may score differently in Gazebo; that gap is the "sim-to-sim" lesson from Lesson 11 again.

## Part 7: The real OpenEvolve

`evolve.py` is a 200-line teaching version. **OpenEvolve** is the real project (free, open source) with a program database, islands, prompts and checkpoints. It talks to any OpenAI-style server, and Ollama has one at `/v1`.

```bash
python3 -m venv ~/venv-evolve
source ~/venv-evolve/bin/activate
pip install -r openevolve_run/requirements.txt
python3 capped_run.py --minutes 20 -- openevolve-run follower.py openevolve_run/evaluator.py \
  --config openevolve_run/config.yaml --iterations 12 --output out/openevolve
```

`capped_run.py` is the wrapper that adds the two limits OpenEvolve does not have: the time cap and the 80 °C stop (OpenEvolve only has an iteration cap). Read `openevolve_run/config.yaml`: it sets the model, turns off diff-style edits (a 3B model cannot write them), and throws away edits outside the `EVOLVE-BLOCK` markers. The best program is `out/openevolve/best/best_program.py`.

CI runs this exact command against a **fake** model server that always answers with a slightly better follower, and checks that OpenEvolve records the improvement. The OpenEvolve version is pinned (`0.4.1`); newer versions may rename settings.

## Part 8: What to look for (and what it means)

- Did the score go up? By how much? Compare with the **hand-tuned** numbers: simply setting `kp = 1.5`, `kd = 0.5` gives about 91. If the model only matched a quick manual tune, say so honestly.
- How many answers were rejected? Open `out/evolve_log.jsonl`. A 3B model often returns prose, forgets the class, or adds imports.
- Did it find something a human would not? Read `out/best_follower.py` and explain *why* it scores higher before you trust it.
- Does the winner still win in Gazebo (Part 6)? And would you let it drive a real robot? (Hint for the answer: it was only ever tested on one route.)

## Exercise

Write the score function yourself and see how easily a careless one gets cheated. See [EXERCISE.md](EXERCISE.md).

## Common problems

| Message | Cause and fix |
|---|---|
| `model problem: cannot use Ollama at ...` | Ollama is not running, or WSL cannot see Windows `localhost` (Part 5, mirrored networking). Test with `curl http://localhost:11434`. |
| `model problem: Ollama answered 404 ... Is the model pulled?` | `ollama pull llama3.2:3b` (about 2 GB, once). |
| `warning: cannot read the GPU temperature` | `nvidia-smi` not found. Update the Windows NVIDIA driver, restart WSL; or accept that the check is off. |
| `GPU is 8x C ... Pausing` | Working as designed. Improve the airflow, or lower `--iterations`. |
| Every answer is `rejected` | Normal for a small model. Try `--iterations 20` once, or give it a better hint in `build_prompt()`. |
| `no /odom received` | Window 1 (the simulator or `fake_robot.py`) is not running yet. |
| Scores in Gazebo are much lower than on the pretend robot | Expected: real physics. Evolve with `--backend ros` instead. |

## What you learned

- Evolutionary code search = model proposes, simulator disposes.
- The score is the real specification. Whatever it rewards, evolution finds, including cheats.
- Limits (iterations, time, temperature) are part of the design, not an afterthought.
- A small local model is a weak mutation operator; the loop around it is what makes it useful at all.

Next: Lesson 13 asks whether a vision-language-action model (SmolVLA) could replace the whole controller, and whether your PC can run one.

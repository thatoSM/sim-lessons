# Lesson 13: Vision-language-action models (SmolVLA): could one replace the whole controller?

By the end you will know what a vision-language-action (VLA) model is, why "action chunks" and asynchronous inference exist, what SmolVLA needs to run, and **why this lesson does not run it on your robot**. You will run a small toy that shows the same timing behaviour, and write the rule that decides when to ask the model for more actions.
Time: about 1 hour. Cost: free. No download, no GPU use.

> **Honest note, read first.** This is a *stretch* lesson. The brief was: run SmolVLA only if it runs on CPU or within 6 GB of VRAM, otherwise explain it. The published numbers say it is small enough. But I could not run it or even read the model files from the cloud (Hugging Face is blocked there), the download is probably over the 500 MB limit you set (so it needs your OK), and the released model was trained for **robot arms**, not a two-wheeled car. So this is an **explainer lesson plus a toy**, and the real thing is in `BACKLOG.md` with what it would take. Everything about SmolVLA below is quoted from the sources at the end, not from a run.

## Part 1: What a VLA is

Compare three ways to make the robot drive to the kitchen:

| Approach | Input | Output | Lesson |
|---|---|---|---|
| PID follower | pose and a list of waypoints | speed, turn | 5 |
| Reinforcement-learning policy | pose, goal | speed, turn | 8 |
| LLM planner + allow-list | a sentence | a checked list of named actions (`go_to kitchen`) | 10 |
| **VLA** | **camera image(s), the robot's own state, and a sentence** | **the low-level motor actions themselves** | this one |

A VLA is one neural network that goes from "see and read" straight to "move". There is no waypoint list, no map, no allow-list in between. That is its promise (it can do things nobody wrote a controller for) and its danger (nothing checks its output except what you add yourself).

**Action chunks.** The network does not output one action per camera frame, that would be too slow. It outputs a **chunk**: the next N actions at once (for example 50 small motor targets). The robot drives the chunk like a recording while the model works on the next one.

**Asynchronous inference.** If the robot waits for the model each time, it stands still while the model thinks. If it asks for the next chunk *early*, while the current one is still playing, there is no pause. The price: the model answers from a camera frame that is already a little old. You can see both effects in Part 3.

## Part 2: What SmolVLA is, and whether your PC can run it

Facts from the sources below (not measured by me):

- **SmolVLA** is an open model from Hugging Face's LeRobot project. The published base model is `lerobot/smolvla_base`, about **450 million parameters** (the action part is about 100 million). That is about 7 times smaller than the 3 billion of `llama3.2:3b`.
- Inputs: one or more RGB camera images, the robot's current joint state (squeezed into one token) and a sentence. Output: a chunk of future actions. Images are cut to 64 tokens each to stay fast.
- Its authors say it is small enough to **run on a CPU, train on one consumer GPU, or even run on a MacBook**. The documentation does not state a memory requirement.
- The documented fine-tune recipe takes about **4 hours on one A100** (a datacentre GPU, many times faster than your GTX 1660 SUPER) for 20 000 steps; for people without a GPU the docs point at a Google Colab notebook.
- The examples and training data are for **SO-100 / SO-101 robot arms** (and LeKiwi).

Run `python3 memory_estimate.py` for the arithmetic of *weights only*:

```
SmolVLA base (published as 450 million)        float32               1.80 GB
SmolVLA base (published as 450 million)        bfloat16 / float16    0.90 GB
...
Both models loaded at once (SmolVLA bfloat16 + llama3.2:3b 4-bit, weights only): 2.5 GB
```

**Verdict for your PC.** On paper the weights (about 0.9 to 1.8 GB) fit easily in 6 GB. On CPU it should run, probably slowly. Nobody has measured the extra memory for images and working data on your machine. Three things stop us from running it in this lesson:

1. **Download size.** Weights alone are likely 1 to 2 GB, above your 500 MB rule. I could not check the real file size from the cloud. Ask before downloading.
2. **Wrong body.** The base model outputs *arm joint targets*. Your robot is a differential-drive car with two numbers (speed, turn). To drive it you would have to **record your own demonstrations** (drive the Gazebo robot by hand while saving camera frames and commands, probably 50 or more episodes) and **fine-tune**. On your GPU that is hours, heat, and an unmeasured amount of VRAM: against the "GPU-safe" rules, so it would need the temperature caps from Lesson 12 and your go-ahead.
3. **Moving recipes.** The LeRobot commands changed between the 2025 announcement (`lerobot/scripts/train.py`) and today's documentation (`lerobot-train`, `lerobot-rollout`). Any recipe I wrote today would be untested on your versions.

The plan to try it for real, if you ever want to, is in `BACKLOG.md`.

## Part 3: See the timing with the toy (no model, no ROS)

```bash
cd ~/sim-lessons && git pull
cd lesson-13
python3 vla_toy.py
```

Expected:

```
instruction: "go to the kitchen"   (1 step = 0.1 s, the model needs 0.5 s per chunk of 1.0 s)
synchronous (wait for the model)   arrived=True in 5.7 s, standing still 2.0 s
asynchronous (ask early)           arrived=True in 4.0 s, standing still 0.5 s
instruction: "dance"  -> {'arrived': False, 'steps': 50, 'idle': 50, 'left_m': nan}
```

Read `vla_toy.py` (about 100 lines):

- `toy_policy()` is the *pretend* model: a proportional controller that rolls forward `chunk_size` steps. It stands in for the neural network. It answers with an **empty chunk** for a sentence it does not understand: doing nothing is the safe default.
- `run()` simulates the timing. The answer to a request arrives `latency_steps` later, computed from the pose **at request time** (stale by the time it arrives).
- **Every action is clamped** to 0.4 m/s and 1.5 rad/s before it moves the robot, and NaN or text becomes 0. A test feeds it `100.0`, `NaN` and `"1"`. Whatever a VLA says, a thin layer of plain code must still sit between it and the motors. Lesson 10's allow-list idea, applied to the lowest level.

## Part 4: Exercise

Write the rule that decides when to request the next chunk: [EXERCISE.md](EXERCISE.md).

## Part 5: Which approach for which job?

| Question | Best tool |
|---|---|
| "Follow these 4 waypoints accurately" | PID (Lesson 5): predictable, tiny, tunable |
| "Go to the kitchen" on a mapped floor | Nav2 + Lesson 10 allow-list: safe, auditable |
| "Pick up the red cup you can see" with an arm | a VLA: this is what it was built for |
| "Drive to the kitchen *by looking*, with no map" | a VLA fine-tuned on your robot, a research project |

For your capstone (voice command to robot), the Lesson 10 design is the right one: the language model only chooses between named, checked actions. A VLA is a good thing to *understand*, not yet a thing to put in the loop.

## What you learned

- A VLA maps images, robot state and a sentence directly to motor actions, in chunks.
- Asynchronous inference trades a little staleness for no waiting.
- A model being small enough for your GPU does not mean it fits your robot: the *action space* has to match, or you need your own training data.
- Keep a dumb safety layer (clamping, do nothing when unsure) between any learned policy and the motors.

## Sources (read for this lesson)

- Hugging Face blog, "SmolVLA: Efficient Vision-Language-Action Model trained on Lerobot Community Data" (`https://huggingface.co/blog/smolvla`, read via its source at `https://raw.githubusercontent.com/huggingface/blog/main/smolvla.md`).
- Paper: arXiv 2506.01844 (abstract only).
- LeRobot documentation page for SmolVLA (`docs/source/smolvla.mdx` in the `huggingface/lerobot` repository).
- Model id: `lerobot/smolvla_base`. The page I could read did not state a licence; check the model card before using it for anything beyond learning.

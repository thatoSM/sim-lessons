"""Lesson 8: RL policy versus the Lesson 5 PID follower on the same waypoint task.

Run: python3 compare.py [--model models/ppo_goto.zip] [--runs 20]
Each run starts the robot at a random pose and visits the square (2,0) (2,2) (0,2) (0,0).
Both controllers get the same start poses, speed limits and time limit.
"""
import argparse
import math
import os
import random
import sys

from env import DT, MAX_SPEED, MAX_TURN, wrap_angle
from policy import RLController, WaypointController, load_model

HERE = os.path.dirname(os.path.abspath(__file__))
SQUARE = [(2.0, 0.0), (2.0, 2.0), (0.0, 2.0), (0.0, 0.0)]
TIME_LIMIT = 90.0  # seconds for the whole square


def run(controller, start):
    """Drive the pretend robot; return a dict of results."""
    x, y, yaw = start
    t, path, turn_change, last_w, steps = 0.0, 0.0, 0.0, 0.0, 0
    while t < TIME_LIMIT and not controller.done:
        v, w, _ = controller.update(x, y, yaw, DT)
        v = min(max(v, 0.0), MAX_SPEED)  # same actuator limits for both
        w = min(max(w, -MAX_TURN), MAX_TURN)
        nx = x + v * math.cos(yaw) * DT
        ny = y + v * math.sin(yaw) * DT
        path += math.hypot(nx - x, ny - y)
        x, y, yaw = nx, ny, wrap_angle(yaw + w * DT)
        turn_change += abs(w - last_w)
        last_w = w
        t += DT
        steps += 1
    return {'ok': controller.done, 'time': t, 'path': path, 'jerk': turn_change / max(steps, 1)}


def summarise(name, results):
    ok = [r for r in results if r['ok']]
    rate = 100.0 * len(ok) / len(results)
    if ok:
        mean = lambda key: sum(r[key] for r in ok) / len(ok)  # noqa: E731
        return f'| {name} | {rate:.0f}% | {mean("time"):.1f} | {mean("path"):.2f} | {mean("jerk"):.3f} |'
    return f'| {name} | {rate:.0f}% | - | - | - |'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default=os.path.join(HERE, 'models', 'ppo_goto.zip'))
    parser.add_argument('--runs', type=int, default=20)
    parser.add_argument('--seed', type=int, default=1)
    args = parser.parse_args()
    if not os.path.exists(args.model):
        sys.exit(f'No model at {args.model}. Train one first: python3 train.py')
    model = load_model(args.model)

    rng = random.Random(args.seed)
    # Start near the origin, any heading: the PID is not allowed an easy start
    starts = [(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(-math.pi, math.pi))
              for _ in range(args.runs)]
    pid = [run(WaypointController(SQUARE), s) for s in starts]
    rl = [run(RLController(model, SQUARE), s) for s in starts]

    print(f'{args.runs} runs, same random starts for both. Averages are over finished runs only.\n')
    print('| controller | finished | time (s) | path (m) | jerk (rad/s per step) |')
    print('|---|---|---|---|---|')
    print(summarise('PID (Lesson 5)', pid))
    print(summarise('RL (PPO)', rl))
    print('\nPerfect path length is 8.00 m. Lower jerk = smoother steering.')


if __name__ == '__main__':
    main()

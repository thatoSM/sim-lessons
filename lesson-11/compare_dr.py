"""Lesson 11: do the policies survive a robot that is not perfect?

Run: python3 compare_dr.py [--episodes 5]
Rows: the Lesson 8 policy (trained on a perfect robot) and the Lesson 11 policy (trained on randomised robots).
Columns: tested on the perfect robot, on 40 random "realistic" robots (strength 1) and on 40 "harsh" ones
(strength 2). The test robots are drawn with a seed the training never uses.
"""
import argparse
import math
import os
import sys

import numpy as np
from env_dr import evaluate
from physics import NOMINAL, SimRobot, sample_physics

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lesson-8'))
from policy import RLController, WaypointController, load_model  # noqa: E402

SQUARE = [(1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)]  # a 1 m square: small, like a robot on a table
DT = 0.05


def follow_waypoints(controller, physics, rng, seconds=90.0):
    """Drive one imperfect robot round the square. The controller sees the pose with the sensor noise."""
    robot = SimRobot(physics, yaw=float(rng.uniform(-math.pi, math.pi)))
    t = 0.0
    while t < seconds and not controller.done:
        x = robot.x + rng.normal(0.0, physics.pos_noise)
        y = robot.y + rng.normal(0.0, physics.pos_noise)
        yaw = robot.yaw + rng.normal(0.0, physics.yaw_noise)
        v, w, _ = controller.update(x, y, yaw, DT)
        robot.step(min(max(v, 0.0), 0.4), min(max(w, -1.5), 1.5), DT)  # the same limits the driver enforces
        t += DT
    return controller.done, t


def waypoint_table(models, robots):
    rows = []
    makers = [('PID (Lesson 5)', lambda: WaypointController(SQUARE))]
    makers += [(name, (lambda m=model: RLController(m, SQUARE))) for name, model in models]
    for name, make in makers:
        rng = np.random.default_rng(2024)  # same noise for everyone
        results = [follow_waypoints(make(), p, rng) for p in robots]
        done = [t for ok, t in results if ok]
        rows.append(f"| {name} | {100 * len(done) / len(results):.0f}% | "
                    f"{(sum(done) / len(done)) if done else float('nan'):.1f} s |")
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--before', default=os.path.join(HERE, '..', 'lesson-8', 'models', 'ppo_goto.zip'))
    parser.add_argument('--after', default=os.path.join(HERE, 'models', 'ppo_dr.zip'))
    parser.add_argument('--robots', type=int, default=40, help='how many random test robots')
    parser.add_argument('--episodes', type=int, default=5, help='episodes per test robot')
    parser.add_argument('--square-robots', type=int, default=30, help='test robots for the waypoint-square table')
    args = parser.parse_args()
    for path in (args.before, args.after):
        if not os.path.exists(path):
            sys.exit(f'No model at {path}. Train one first: python3 train_dr.py')

    # WHY a seed that training never uses: these robots are new to both policies
    rng = np.random.default_rng(12345)
    realistic = [sample_physics(rng, 1.0) for _ in range(args.robots)]
    harsh = [sample_physics(rng, 2.0) for _ in range(args.robots)]
    rows, models = [], []
    for name, path in (('L8 policy (perfect robot only)', args.before), ('L11 policy (randomised robots)', args.after)):
        model = load_model(path)
        models.append((name, model))
        rows.append((name, evaluate(model, [NOMINAL] * 10, args.episodes),
                     evaluate(model, realistic, args.episodes), evaluate(model, harsh, args.episodes)))

    print(f'{args.robots} random robots x {args.episodes} episodes each, same goals for both policies.\n')
    print('| policy | perfect robot | realistic robots (1x) | harsh robots (2x) |')
    print('|---|---|---|---|')
    for name, *cells in rows:
        text = ' | '.join(f"{c['success'] * 100:.0f}% in {c['seconds']:.1f} s" for c in cells)
        print(f'| {name} | {text} |')
    print('\nEach cell: share of episodes that reached the goal within 20 s, and the average time of those that did.')

    # A harder, more realistic task: follow four waypoints in a row (Lesson 5's task, a 1 m square)
    square_robots = [sample_physics(np.random.default_rng(777 + i), 1.0) for i in range(args.square_robots)]
    print(f'\nWaypoint square (1 m), {args.square_robots} realistic robots, 90 s limit:\n')
    print('| controller | finished the square | average time |')
    print('|---|---|---|')
    print('\n'.join(waypoint_table(models, square_robots)))


if __name__ == '__main__':
    main()

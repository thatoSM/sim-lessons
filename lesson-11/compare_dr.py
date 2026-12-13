"""Lesson 11: do the policies survive a robot that is not perfect?

Run: python3 compare_dr.py [--episodes 5]
Rows: the Lesson 8 policy (trained on a perfect robot) and the Lesson 11 policy (trained on randomised robots).
Columns: tested on the perfect robot, on 40 random "realistic" robots (strength 1) and on 40 "harsh" ones
(strength 2). The test robots are drawn with a seed the training never uses.
"""
import argparse
import os
import sys

import numpy as np
from env_dr import evaluate
from physics import NOMINAL, sample_physics

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lesson-8'))
from policy import load_model  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--before', default=os.path.join(HERE, '..', 'lesson-8', 'models', 'ppo_goto.zip'))
    parser.add_argument('--after', default=os.path.join(HERE, 'models', 'ppo_dr.zip'))
    parser.add_argument('--robots', type=int, default=40, help='how many random test robots')
    parser.add_argument('--episodes', type=int, default=5, help='episodes per test robot')
    args = parser.parse_args()
    for path in (args.before, args.after):
        if not os.path.exists(path):
            sys.exit(f'No model at {path}. Train one first: python3 train_dr.py')

    # WHY a seed that training never uses: these robots are new to both policies
    rng = np.random.default_rng(12345)
    realistic = [sample_physics(rng, 1.0) for _ in range(args.robots)]
    harsh = [sample_physics(rng, 2.0) for _ in range(args.robots)]
    rows = []
    for name, path in (('L8 policy (perfect robot only)', args.before), ('L11 policy (randomised robots)', args.after)):
        model = load_model(path)
        rows.append((name, evaluate(model, [NOMINAL] * 10, args.episodes),
                     evaluate(model, realistic, args.episodes), evaluate(model, harsh, args.episodes)))

    print(f'{args.robots} random robots x {args.episodes} episodes each, same goals for both policies.\n')
    print('| policy | perfect robot | realistic robots (1x) | harsh robots (2x) |')
    print('|---|---|---|---|')
    for name, *cells in rows:
        text = ' | '.join(f"{c['success'] * 100:.0f}% in {c['seconds']:.1f} s" for c in cells)
        print(f'| {name} | {text} |')
    print('\nEach cell: share of episodes that reached the goal within 20 s, and the average time of those that did.')


if __name__ == '__main__':
    main()

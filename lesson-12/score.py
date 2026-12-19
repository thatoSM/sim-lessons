"""Score one follower file. Prints ONE line of JSON. Run: python3 score.py follower.py [--backend plain|ros]

evolve.py runs this in a separate process with a time limit, so an evolved program that loops forever
or crashes cannot take the evolver down with it.
"""
import argparse
import json
import sys

sys.dont_write_bytecode = True  # WHY: rewritten candidate files can look "unchanged" to Python's cache


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file')
    p.add_argument('--backend', choices=['plain', 'ros'], default='plain')
    p.add_argument('--route', default=None, help='square (default for plain) or short')
    p.add_argument('--wall-limit', type=float, default=120.0, help='ros backend: give up after this many real seconds')
    args = p.parse_args()
    try:
        if args.backend == 'plain':
            import robot_sim
            result = robot_sim.evaluate_file(args.file, args.route or 'square')
        else:
            import score_ros
            result = score_ros.evaluate_file(args.file, args.route or 'square', args.wall_limit)
    except Exception as e:  # a broken candidate is a score of 0, not a crash
        result = {'score': 0.0, 'error': f'{type(e).__name__}: {e}'[:300]}
    print(json.dumps(result))


if __name__ == '__main__':
    main()

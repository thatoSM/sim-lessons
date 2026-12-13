"""Check your randomiser WITHOUT ROS. Run from the lesson-11 folder: python3 check_exercise.py
Pass a different file to check another version: python3 check_exercise.py some_file.py
"""
import importlib.util
import sys

import numpy as np
from physics import NOMINAL


def load(path):
    spec = importlib.util.spec_from_file_location('randomise', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


if __name__ == '__main__':
    file = sys.argv[1] if len(sys.argv) > 1 else 'exercise/randomise.py'
    fn = load(file).sample_physics
    problems = []

    if fn(np.random.default_rng(0), 0.0) != NOMINAL:
        problems.append('strength 0 must give the perfect robot (NOMINAL): every random offset is multiplied by strength')
    robots = [fn(np.random.default_rng(i), 1.0) for i in range(300)]
    gains = [r.gain_left for r in robots] + [r.gain_right for r in robots]
    if max(gains) - min(gains) < 0.3:
        problems.append('the motor gains hardly vary (TODO 1): expected roughly 0.65 to 1.35')
    if min(gains) < 0.2:
        problems.append('a motor gain below 0.2: use max(0.2, ...) (TODO 1)')
    delays = {r.latency_steps for r in robots}
    if max(delays) < 4 or not all(isinstance(d, int) for d in delays):
        problems.append('latency_steps should be a whole number from 0 up to about 6 (TODO 2)')
    if max(r.pos_noise for r in robots) < 0.03 or max(r.yaw_noise for r in robots) < 0.06:
        problems.append('the sensor noise is too small or missing (TODO 3)')
    a, b = fn(np.random.default_rng(7), 1.0), fn(np.random.default_rng(7), 1.0)
    if a != b:
        problems.append('the same seed must give the same robot: only draw random numbers from rng')
    harsh = [fn(np.random.default_rng(i), 2.0) for i in range(300)]
    if max(r.latency_steps for r in harsh) <= max(delays):
        problems.append('strength 2 should reach larger delays than strength 1')

    if problems:
        print('NOT YET:')
        for p in problems:
            print(' -', p)
        sys.exit(1)
    print(f'ok: gains {min(gains):.2f} to {max(gains):.2f}, delays 0 to {max(delays)} steps, same seed gives the same robot')
    print('PASS')

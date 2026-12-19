"""Check your chunking rule. Run from the lesson-13 folder: python3 check_exercise.py [other_file.py]"""
import importlib.util
import sys

import vla_toy


def load(path):
    spec = importlib.util.spec_from_file_location('chunking_file', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(path):
    decide = load(path).should_request
    problems = []
    if decide(0, True, 5):
        problems.append('must NOT ask while a request is already in flight')
    if not decide(0, False, 0):
        problems.append('must ask when the queue is empty and nothing is in flight')
    if decide(6, False, 5):
        problems.append('must not ask while the queue is longer than the threshold')
    if not decide(5, False, 5):
        problems.append('must ask when the queue length equals the threshold')
    sync = vla_toy.run('go to the kitchen', threshold=0, decide=decide)
    asyn = vla_toy.run('go to the kitchen', threshold=5, decide=decide)
    print(f"sync : arrived={sync['arrived']} in {sync['steps'] / 10:.1f} s, still {sync['idle'] / 10:.1f} s")
    print(f"async: arrived={asyn['arrived']} in {asyn['steps'] / 10:.1f} s, still {asyn['idle'] / 10:.1f} s")
    if not (sync['arrived'] and asyn['arrived']):
        problems.append('the robot did not arrive (does it ever ask for a chunk?)')
    elif asyn['steps'] >= sync['steps']:
        problems.append('asking early (threshold 5) should arrive sooner than waiting (threshold 0)')
    for p in problems:
        print('NOT YET:', p)
    print('PASS' if not problems else f'{len(problems)} check(s) failed')
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'exercise/chunking.py'))

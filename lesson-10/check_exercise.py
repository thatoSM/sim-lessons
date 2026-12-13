"""Check your exercise WITHOUT ROS. Run from the lesson-10 folder: python3 check_exercise.py
Pass a different file to check another version: python3 check_exercise.py some_file.py
"""
import importlib.util
import sys

from allowlist import ACTIONS, validate
from executor import HANDLERS, DryRunRobot, execute


def load(path):
    spec = importlib.util.spec_from_file_location('wait_action', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def wait(arg, **extra):
    return [{'action': 'wait', 'args': {'seconds': arg, **extra}}]


if __name__ == '__main__':
    file = sys.argv[1] if len(sys.argv) > 1 else 'exercise/wait_action.py'
    mod = load(file)
    actions = {**ACTIONS, 'wait': mod.WAIT_SPEC}
    handlers = {**HANDLERS, 'wait': mod.run_wait}

    # (name, plan, should the allow-list accept it?)
    cases = [
        ('wait 5 seconds', wait(5), True),
        ('wait 0 seconds', wait(0), True),
        ('wait 30 seconds (the limit)', wait(30), True),
        ('wait 500 seconds is too long', wait(500), False),
        ('a negative wait', wait(-1), False),
        ('a wait given as text', wait('5'), False),
        ('True is not a number of seconds', wait(True), False),
        ('wait with a made-up extra parameter', wait(5, volume=11), False),
        ('wait without seconds', [{'action': 'wait', 'args': {}}], False),
        ('go_to still works', [{'action': 'go_to', 'args': {'place': 'kitchen'}}], True),
    ]
    failed = 0
    for name, plan, expected in cases:
        _, errors = validate(plan, actions)
        got = not errors
        failed += got != expected
        print(f"{'ok  ' if got == expected else 'FAIL'} {name}: accepted={got}, expected {expected}")

    robot = DryRunRobot()
    steps, errors = validate([*wait(3), {'action': 'go_to', 'args': {'place': 'kitchen'}}], actions)
    if not errors:
        execute(steps, robot, handlers, say=lambda *_: None)
    expected_log = [('wait', 3.0), ('go_to', 3.0, 2.0)]
    ran = robot.log == expected_log
    failed += not ran
    print(f"{'ok  ' if ran else 'FAIL'} the executor waits, then drives: {robot.log} (expected {expected_log})")

    print('PASS' if not failed else f'NOT YET: {failed} checks failed')
    sys.exit(1 if failed else 0)

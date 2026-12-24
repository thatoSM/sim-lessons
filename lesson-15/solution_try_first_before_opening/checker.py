"""SOLUTION. Try exercise/checker.py yourself first."""
import math

from actions import ACTIONS, MAX_STEPS


def check_value(spec, value):
    """Return True if this one value is allowed by its spec."""
    if spec['type'] == 'place':
        return isinstance(value, str) and value in spec['choices']
    if spec['type'] == 'number':
        # WHY the bool test: in Python True is a number, and "turn True degrees" must not pass
        return (isinstance(value, (int, float)) and not isinstance(value, bool)
                and math.isfinite(value) and spec['min'] <= value <= spec['max'])
    if spec['type'] == 'text':
        # WHY isprintable: hidden control characters can mess up your terminal
        return isinstance(value, str) and 0 < len(value) <= spec['max_len'] and value.isprintable()
    return False  # an unknown type is never allowed


def check(plan):
    """Return (True, '') if the WHOLE plan may run, else (False, 'why not')."""
    if not isinstance(plan, list) or not plan:
        return False, 'the plan is empty or not a list'
    if len(plan) > MAX_STEPS:
        return False, f'more than {MAX_STEPS} steps'
    for number, step in enumerate(plan, start=1):
        if not isinstance(step, dict) or set(step) != {'action', 'args'}:
            return False, f'step {number} is not an action with args'
        name, args = step['action'], step['args']
        if not isinstance(name, str) or name not in ACTIONS:
            return False, f'step {number}: {name!r} is not on the list'
        params = ACTIONS[name]['params']
        if not isinstance(args, dict) or set(args) != set(params):
            return False, f'step {number}: {name} needs exactly {sorted(params)}'
        for pname, spec in params.items():
            if not check_value(spec, args[pname]):
                return False, f'step {number}: bad {pname}: {args[pname]!r}'
    return True, ''

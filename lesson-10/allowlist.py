"""Lesson 10: THE safety layer. A list of everything the robot is allowed to do, and a checker.

The language model only *proposes* a plan. This file decides whether the plan may run. It does not
matter how clever or how fooled the model is: anything not in ACTIONS, or with a value outside its
range, is rejected, the WHOLE plan is dropped, and nothing moves.

ACTIONS is plain data, on purpose. The same table is also used to tell the model which functions exist
(planner.py), so the list the model sees and the list we enforce can never drift apart.
"""
import math

from places import PLACES, normalise

MAX_STEPS = 8  # a plan longer than this is more likely a mistake than a wish

# 'type' is one of: place, place_list, number.   'min' / 'max' limit numbers, 'min_items' / 'max_items' lists.
ACTIONS = {
    'go_to': {
        'doc': 'Drive to a named place on the map, avoiding obstacles.',
        'params': {'place': {'type': 'place', 'required': True}},
    },
    'stop': {
        'doc': 'Stop moving at once and cancel the rest of the plan.',
        'params': {},
    },
    'rotate': {
        'doc': 'Turn on the spot. Positive degrees = left (counter-clockwise), negative = right.',
        'params': {
            'degrees': {'type': 'number', 'min': -360.0, 'max': 360.0, 'required': True},
            'speed': {'type': 'number', 'min': 0.1, 'max': 1.0, 'default': 0.5,
                      'doc': 'turn rate in radians per second'},
        },
    },
    'patrol': {
        'doc': 'Visit several named places in order, one after the other.',
        'params': {'places': {'type': 'place_list', 'min_items': 2, 'max_items': 5, 'required': True}},
    },
}


def _is_number(v):
    # WHY the bool check: in Python True is an int, and "rotate by True degrees" must not pass
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _check_value(action, name, spec, value, places, errors):
    """Check one argument; return the cleaned value, or None after adding to errors."""
    where = f'{action}.{name}'
    kind = spec['type']
    if kind == 'place':
        place = normalise(value) if isinstance(value, str) else None
        if place not in places:
            errors.append(f'{where}: {value!r} is not a known place (allowed: {", ".join(sorted(places))})')
            return None
        return place
    if kind == 'place_list':
        if not isinstance(value, list):
            errors.append(f'{where}: must be a list of places')
            return None
        if not spec['min_items'] <= len(value) <= spec['max_items']:
            errors.append(f'{where}: needs {spec["min_items"]} to {spec["max_items"]} places, got {len(value)}')
            return None
        cleaned = [_check_value(action, name, {'type': 'place'}, v, places, errors) for v in value]
        return None if None in cleaned else cleaned
    if kind == 'number':
        if not _is_number(value):
            errors.append(f'{where}: {value!r} is not a number')
            return None
        if not spec['min'] <= value <= spec['max']:
            errors.append(f'{where}: {value} is outside the allowed range {spec["min"]} to {spec["max"]}')
            return None
        return float(value)
    errors.append(f'{where}: unknown parameter type {kind!r} in the allow-list')  # a bug in the table
    return None


def validate(steps, actions=ACTIONS, places=PLACES):
    """Return (clean_steps, errors). If errors is not empty, run NOTHING."""
    errors = []
    if not isinstance(steps, list) or not steps:
        return [], ['the plan is empty: no actions were proposed']
    if len(steps) > MAX_STEPS:
        return [], [f'the plan has {len(steps)} steps; at most {MAX_STEPS} are allowed']
    clean = []
    for i, step in enumerate(steps, start=1):
        tag = f'step {i}'
        if not isinstance(step, dict) or set(step) - {'action', 'args'} or 'action' not in step:
            errors.append(f'{tag}: must look like {{"action": ..., "args": {{...}}}}')
            continue
        name = step['action']
        args = step.get('args', {})
        if not isinstance(name, str) or name not in actions:
            errors.append(f'{tag}: action {name!r} is not on the allow-list (allowed: {", ".join(sorted(actions))})')
            continue
        if not isinstance(args, dict):
            errors.append(f'{tag}: args must be an object')
            continue
        params = actions[name]['params']
        for extra in sorted(set(args) - set(params)):
            errors.append(f'{tag}: {name} has no parameter {extra!r}')
        cleaned, ok = {}, not (set(args) - set(params))
        for pname, spec in params.items():
            if pname not in args:
                if spec.get('required'):
                    errors.append(f'{tag}: {name} needs the parameter {pname!r}')
                    ok = False
                elif 'default' in spec:
                    cleaned[pname] = spec['default']
                continue
            before = len(errors)
            value = _check_value(f'{tag} {name}', pname, spec, args[pname], places, errors)
            if len(errors) > before:
                ok = False
            else:
                cleaned[pname] = value
        if ok:
            clean.append({'action': name, 'args': cleaned})
    return ([], errors) if errors else (clean, [])

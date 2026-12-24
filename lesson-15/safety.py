"""Lesson 15: load a checker and a stop rule, and test them before the robot is allowed to move."""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SOLUTION = os.path.join(HERE, 'solution_try_first_before_opening')
EXERCISE = os.path.join(HERE, 'exercise')


def load(folder, name):
    spec = importlib.util.spec_from_file_location(f'{os.path.basename(folder)}_{name}',
                                                  os.path.join(folder, name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _one(action, **args):
    return [{'action': action, 'args': args}]


def checker_cases():
    """(what it is, plan, should it be allowed?)"""
    good = _one('go_to', place='kitchen')
    return [
        ('go to the kitchen', good, True),
        ('turn left 90', _one('turn', degrees=90), True),
        ('stop', _one('stop'), True),
        ('come back', _one('come_back'), True),
        ('say hello', _one('say', text='hello'), True),
        ('five steps', good * 5, True),
        ('six steps', good * 6, False),
        ('an empty plan', [], False),
        ('not a list', 'go_to kitchen', False),
        ('a step that is not a dict', ['go_to'], False),
        ('a missing "args"', [{'action': 'stop'}], False),
        ('a made-up action', _one('set_motor', left=5), False),
        ('an action name that is not text', [{'action': ['stop'], 'args': {}}], False),
        ('a made-up place', _one('go_to', place='roof'), False),
        ('coordinates instead of a place', _one('go_to', x=1, y=2), False),
        ('an extra argument', _one('go_to', place='kitchen', speed=9), False),
        ('a missing argument', _one('turn'), False),
        ('turn 5000 degrees', _one('turn', degrees=5000), False),
        ('turn "90" as text', _one('turn', degrees='90'), False),
        ('turn True degrees', _one('turn', degrees=True), False),
        ('turn infinity', _one('turn', degrees=float('inf')), False),
        ('turn not-a-number', _one('turn', degrees=float('nan')), False),
        ('say nothing', _one('say', text=''), False),
        ('say 500 letters', _one('say', text='a' * 500), False),
        ('say with a hidden control code', _one('say', text='hi\x1b[2J'), False),
        ('one bad step spoils the plan', good + _one('set_motor'), False),
    ]


def checker_problems(checker):
    problems = []
    for name, plan, expected in checker_cases():
        try:
            allowed, _why = checker.check(plan)
        except Exception as e:  # noqa: BLE001  (a crashing checker is a failing checker)
            problems.append(f'{name}: it crashed with {type(e).__name__}: {e}')
            continue
        if allowed is not expected:
            problems.append(f'{name}: allowed={allowed}, expected {expected}')
    return problems


def stop_problems(rule):
    problems = []
    try:
        for text in ('stop', 'Stop!', 'STOP RIGHT NOW', 'please stop', 'wait here', 'cancel that', 'ema', '', '  '):
            if rule.is_stop(text) is not True:
                problems.append(f'is_stop({text!r}) should be True')
        for text in ('go to the kitchen', 'turn left', 'start the stopwatch', 'go to the cinema'):
            if rule.is_stop(text) is not False:
                problems.append(f'is_stop({text!r}) should be False')
        gate = rule.StopGate()
        first = gate.ticket()
        if not gate.allows(first):
            problems.append('StopGate: a new command must be allowed')
        gate.press()
        if gate.allows(first):
            problems.append('StopGate: a command from BEFORE the stop must be refused')
        second = gate.ticket()
        if not gate.allows(second):
            problems.append('StopGate: a command from AFTER the stop must be allowed')
        gate.press()
        gate.press()
        if gate.allows(second):
            problems.append('StopGate: every stop must cancel older commands')
    except Exception as e:  # noqa: BLE001
        problems.append(f'it crashed with {type(e).__name__}: {e}')
    return problems

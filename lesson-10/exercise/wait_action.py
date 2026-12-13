"""Lesson 10 exercise: teach the robot a NEW action, "wait", and put it on the allow-list.

Check with:  python3 check_exercise.py
"""

# TODO 1: fill in the allow-list entry for "wait". Copy the shape of 'rotate' in allowlist.py.
#         It needs a 'doc' sentence and one required number parameter called 'seconds',
#         from 0 up to 30 (a longer wait is more likely a mistake than a wish).
WAIT_SPEC = {
    'doc': 'TODO',
    'params': {},
}


def run_wait(robot, args):
    """Called by the executor for a validated {"action": "wait", "args": {"seconds": ...}} step."""
    # TODO 2: make the robot wait: robot.wait(...) with the number of seconds from args.
    #         Return True when it finished (the executor stops the plan on False).
    return True

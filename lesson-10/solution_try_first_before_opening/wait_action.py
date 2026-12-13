"""Lesson 10 exercise solution."""

WAIT_SPEC = {
    'doc': 'Stay where you are for a number of seconds, then carry on with the plan.',
    'params': {'seconds': {'type': 'number', 'min': 0.0, 'max': 30.0, 'required': True}},
}


def run_wait(robot, args):
    return robot.wait(args['seconds'])

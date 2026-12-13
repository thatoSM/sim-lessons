"""Lesson 10: run a plan that has ALREADY passed allowlist.validate(). No ROS in this file.

A "robot" is any object with go_to(x, y), rotate(radians, speed), stop() and wait(seconds).
ros_robot.py is the real one (Nav2); DryRunRobot below just writes down what it was asked to do.
"""
import math

from places import PLACES


class DryRunRobot:
    """Pretend robot for tests and for trying the commander without ROS."""

    def __init__(self):
        self.log = []

    def go_to(self, x, y):
        self.log.append(('go_to', x, y))
        return True

    def rotate(self, radians, speed):
        self.log.append(('rotate', radians, speed))
        return True

    def stop(self):
        self.log.append(('stop',))

    def wait(self, seconds):
        self.log.append(('wait', seconds))
        return True


def run_go_to(robot, args):
    return robot.go_to(*PLACES[args['place']])


def run_stop(robot, args):
    robot.stop()
    return None  # None = "stopped on purpose, skip the rest of the plan"


def run_rotate(robot, args):
    return robot.rotate(math.radians(args['degrees']), args['speed'])


def run_patrol(robot, args):
    return all(robot.go_to(*PLACES[p]) for p in args['places'])  # stops at the first place it cannot reach


# One handler per allowed action. A handler returns True to continue, False if it FAILED, None if it
# stopped the plan on purpose.
HANDLERS = {'go_to': run_go_to, 'stop': run_stop, 'rotate': run_rotate, 'patrol': run_patrol}


def execute(steps, robot, handlers=HANDLERS, say=print):
    """Run the steps in order. Returns False only if a step failed."""
    for i, step in enumerate(steps, start=1):
        say(f'  step {i}/{len(steps)}: {step["action"]} {step["args"]}')
        result = handlers[step['action']](robot, step['args'])
        if result is None:
            say('  stopped; the rest of the plan is cancelled')
            return True
        if not result:
            say('  a step failed; the rest of the plan is cancelled')
            return False
    return True

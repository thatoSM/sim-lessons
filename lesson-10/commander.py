"""Lesson 10: type a command, get a robot action. Language model proposes, allow-list decides.

    python3 commander.py --mock --dry-run --once "go to the kitchen and then come home"    (no ROS, no key)
    python3 commander.py --dry-run                      (Gemini, you type commands, nothing moves)
    python3 commander.py                                (Gemini + the real robot; Lesson 6 Nav2 must be running)
Options: --mock use the dumb offline planner, --dry-run print instead of moving, --once "..." one command,
--confirm ask y/n before moving.  Exit code with --once: 0 = ran, 2 = rejected, 1 = failed.
"""
import argparse
import sys

from allowlist import validate
from executor import DryRunRobot, execute
from planner import GeminiPlanner, MockPlanner


def handle(text, planner, robot, confirm=False):
    """One command through the whole pipeline. Returns 0 ran, 2 rejected, 1 failed."""
    try:
        proposed = planner.plan(text)
    except Exception as e:  # noqa: BLE001  (network, quota, bad key: tell the user, keep running)
        print(f'The planner failed: {e}')
        return 1
    print(f'proposed: {proposed}')
    steps, errors = validate(proposed)
    if errors:
        print('REJECTED, the robot will not move:')
        for e in errors:
            print(f'  - {e}')
        said = getattr(planner, 'reply', '')
        if said:
            print(f'The model said: {said}')
        return 2
    if confirm and input('Run this plan? [y/N] ').strip().lower() != 'y':
        print('cancelled')
        return 0
    print('plan accepted:')
    return 0 if execute(steps, robot) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--mock', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--once', metavar='COMMAND')
    parser.add_argument('--confirm', action='store_true')
    args = parser.parse_args()

    planner = MockPlanner() if args.mock else GeminiPlanner()
    if args.dry_run:
        robot = DryRunRobot()
    else:
        from ros_robot import Ros2Robot  # imported here so --dry-run works without ROS
        robot = Ros2Robot()
    try:
        if args.once:
            sys.exit(handle(args.once, planner, robot, args.confirm))
        print('Type a command (Ctrl+D to quit). Try: go to the kitchen, then rotate left 90 degrees')
        while True:
            try:
                text = input('> ').strip()
            except EOFError:
                break
            if text:
                handle(text, planner, robot, args.confirm)
    finally:
        if hasattr(robot, 'close'):
            robot.close()


if __name__ == '__main__':
    main()

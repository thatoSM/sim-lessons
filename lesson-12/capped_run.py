"""Run any command, but stop it after N minutes or when the GPU reaches 80 C. Used for the real OpenEvolve.

  python3 capped_run.py --minutes 20 -- openevolve-run follower.py openevolve_run/evaluator.py ...

OpenEvolve only knows an iteration cap. This wrapper adds the two caps that protect your PC.
"""
import argparse
import subprocess
import sys
import time

import guard


def run_capped(cmd, minutes, read=guard.read_gpu, poll=10.0, clock=time.monotonic, sleep=time.sleep,
               log=print, popen=subprocess.Popen):
    """Return (exit code, reason). reason is None when the command finished by itself."""
    seconds = min(minutes, guard.HARD_MAX_MINUTES) * 60.0
    start = clock()
    proc = popen(cmd)
    while True:
        code = proc.poll()
        if code is not None:
            return code, None
        reason = None
        if clock() - start >= seconds:
            reason = f'time cap of {min(minutes, guard.HARD_MAX_MINUTES):.0f} minutes'
        else:
            info = read()
            if info is not None and info[0] >= guard.TEMP_LIMIT_C:
                reason = f'GPU at {info[0]} C (limit {guard.TEMP_LIMIT_C})'
        if reason:
            log(f'stopping the command: {reason}')
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
            return 1, reason
        sleep(poll)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--minutes', type=float, default=20.0, help=f'hard max {guard.HARD_MAX_MINUTES:.0f}')
    p.add_argument('cmd', nargs=argparse.REMAINDER, help='after a --')
    args = p.parse_args()
    cmd = args.cmd[1:] if args.cmd[:1] == ['--'] else args.cmd
    if not cmd:
        p.error('give a command after --')
    code, reason = run_capped(cmd, args.minutes)
    if reason:
        print('Stopped early. Wait a few minutes, then run again (OpenEvolve keeps its checkpoints).')
    return code


if __name__ == '__main__':
    sys.exit(main())

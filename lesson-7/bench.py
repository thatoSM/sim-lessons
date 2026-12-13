"""Lesson 7: time the PYTHON control step from Lesson 5. Run the C++ one too and compare.

    python3 bench.py                         (Python)
    ~/ros2_ws/install/follower_cpp/lib/follower_cpp/follower_bench     (C++)
Both drive a pretend robot around a square over and over, using the same maths.
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lesson-5'))
from controller import WaypointController  # noqa: E402


def main():
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 200000  # Python is slower, so fewer steps
    ctl = WaypointController([(2.0, 0.0), (2.0, 2.0), (0.0, 2.0), (0.0, 0.0)])
    x = y = yaw = checksum = 0.0
    dt = 0.05
    start = time.perf_counter()
    for _ in range(steps):
        if ctl.done:
            ctl.index = 0
            ctl.heading_pid.reset()
        v, w, _ = ctl.update(x, y, yaw, dt)
        x += v * math.cos(yaw) * dt
        y += v * math.sin(yaw) * dt
        yaw += w * dt
        checksum += x + y
    elapsed = time.perf_counter() - start
    print(f'Python: {elapsed / steps * 1e6:.3f} microseconds per control step '
          f'({steps} steps, checksum {checksum:.1f})')


if __name__ == '__main__':
    main()

"""Check your exercise WITHOUT Gazebo. Run from the lesson-5 folder: python3 check_exercise.py

Simulates the robot starting on y = 0, facing +x, with the line at y = 1, for 40 seconds.
Pass a different file to check another version: python3 check_exercise.py some_file.py
"""
import importlib.util
import math
import sys


def load(path):
    spec = importlib.util.spec_from_file_location('line_follower', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(path):
    ctl = load(path).LineController(line_y=1.0, speed=0.3)
    x = y = yaw = highest = 0.0
    dt = 0.05
    for _ in range(int(40.0 / dt)):
        v, w = ctl.update(x, y, yaw, dt)
        x += v * math.cos(yaw) * dt
        y += v * math.sin(yaw) * dt
        yaw += w * dt
        highest = max(highest, y)
    return y, yaw, highest


if __name__ == '__main__':
    file = sys.argv[1] if len(sys.argv) > 1 else 'exercise/line_follower.py'
    y, yaw, highest = run(file)
    print(f'after 40 s: y={y:.3f} (goal 1.0), heading={yaw:.3f} rad (goal 0), highest y={highest:.2f}')
    ok = abs(y - 1.0) < 0.05 and abs(yaw) < 0.1 and highest < 1.15
    print('PASS' if ok else 'NOT YET: the robot did not settle on the line (or overshot a lot)')
    sys.exit(0 if ok else 1)

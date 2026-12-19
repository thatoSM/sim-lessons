"""A pretend robot that is deliberately NOT perfect, so there is something for evolution to fix.

Compared with Lesson 5's perfect robot it has: a delay between command and motor (latency), motors that
take time to reach the commanded speed (lag), and a little random heading noise. The noise uses a fixed
seed, so the same program always gets the same score.
"""
import importlib.util
import math
import random
from collections import deque

from metrics import REACH_TOL, ROUTES, score_trace

DT = 0.05
LATENCY_S = 0.4
LAG_TAU_S = 0.6
NOISE_RAD = 0.01
SEEDS = (1, 2, 3)


def load_follower(path):
    spec = importlib.util.spec_from_file_location('evolved_follower', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def clamp(value, limit):
    if not isinstance(value, (int, float)) or value != value:  # a NaN is never equal to itself
        return 0.0
    return max(-limit, min(limit, float(value)))


def run_once(follower, route='square', seed=1):
    waypoints, limit = ROUTES[route]
    ctl = follower.Controller(waypoints)
    rng = random.Random(seed)
    x = y = yaw = 0.0
    v_now = w_now = 0.0
    delay = deque([(0.0, 0.0)] * max(1, round(LATENCY_S / DT)))
    trace = [(0.0, 0.0, 0.0)]
    reached = 0
    t = 0.0
    while t < limit and reached < len(waypoints):
        v_cmd, w_cmd = ctl.update(x, y, yaw, DT)[:2]
        delay.append((clamp(v_cmd, follower.MAX_SPEED), clamp(w_cmd, follower.MAX_TURN)))
        v_set, w_set = delay.popleft()
        a = DT / LAG_TAU_S
        v_now += a * (v_set - v_now)
        w_now += a * (w_set - w_now)
        x += v_now * math.cos(yaw) * DT
        y += v_now * math.sin(yaw) * DT
        yaw += w_now * DT + rng.gauss(0.0, NOISE_RAD)
        t += DT
        trace.append((t, x, y))
        gx, gy = waypoints[reached]
        if math.hypot(gx - x, gy - y) < REACH_TOL:
            reached += 1  # WHY here: the robot's real position decides, not what the controller claims
    return score_trace(trace, reached, len(waypoints), waypoints, limit)


def evaluate_file(path, route='square', seeds=SEEDS):
    """Average over a few seeds so one lucky run does not win."""
    follower = load_follower(path)
    runs = [run_once(follower, route, s) for s in seeds]
    out = dict(runs[0])
    out['score'] = round(sum(r['score'] for r in runs) / len(runs), 3)
    out['reached'] = min(r['reached'] for r in runs)
    out['time_s'] = round(sum(r['time_s'] for r in runs) / len(runs), 2)
    out['driven_m'] = round(sum(r['driven_m'] for r in runs) / len(runs), 2)
    out['backend'] = 'plain'
    return out

"""The score. One function, used by every backend (pretend robot, ROS, Gazebo), so scores are comparable.

The language model never sees this file's code, only the numbers it produces.
"""
import math

REACH_TOL = 0.15  # metres: the SCORER decides when a waypoint counts, never the evolved code
MAX_SPEED = 0.4

ROUTES = {
    # name: (waypoints, time limit in seconds)
    'square': ([(2.0, 0.0), (2.0, 2.0), (0.0, 2.0), (0.0, 0.0)], 90.0),
    'short': ([(1.0, 0.0), (1.0, 1.0)], 60.0),
}


def route_length(waypoints):
    pts = [(0.0, 0.0)] + list(waypoints)
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def score_trace(trace, reached, n_waypoints, waypoints, time_limit):
    """trace = [(t, x, y), ...]. Returns a dict of numbers; 'score' is 0..100, higher is better.

    50 points: waypoints reached, in order (fraction).
    35 points: finishing fast: ideal time (route length / top speed) divided by your time.
    15 points: driving straight, no wandering (ideal length / driven length, at most 1).
    The last two only count if every waypoint was reached.
    """
    t_end = trace[-1][0] if trace else time_limit
    driven = sum(math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(trace, trace[1:]))
    all_reached = reached >= n_waypoints
    reach_pts = 50.0 * reached / n_waypoints
    ideal = route_length(waypoints)
    speed_pts = 35.0 * min(1.0, (ideal / MAX_SPEED) / t_end) if (all_reached and t_end > 0) else 0.0
    straight_pts = 15.0 * min(1.0, ideal / driven) if (all_reached and driven > 0) else 0.0
    return {
        'score': round(reach_pts + speed_pts + straight_pts, 3),
        'reached': reached,
        'of': n_waypoints,
        'time_s': round(t_end, 2),
        'driven_m': round(driven, 2),
        'ideal_m': round(ideal, 2),
    }

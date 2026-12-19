"""Lesson 12 exercise: write the score ("fitness") that evolution will chase.

Whatever you reward is what evolution will find, including cheats. Fill in the three TODOs, then run
`python3 check_exercise.py` from the lesson-12 folder.
"""


def fitness(reached, total, time_s, ideal_time_s, turn_reversals):
    """Return a number from 0 to 100. Higher is better.

    reached:        how many waypoints the robot got to (0..total)
    total:          how many waypoints there are
    time_s:         how long the run took
    ideal_time_s:   the fastest possible time (route length / top speed)
    turn_reversals: how often the robot flipped between turning left and turning right (wobble)
    """
    # TODO 1: points for waypoints reached. Give up to 50 points: 50 * reached / total.
    reach_points = 0.0

    # TODO 2: points for speed, but ONLY if every waypoint was reached (otherwise 0).
    # Up to 30 points: 30 * ideal_time_s / time_s, and never more than 30.
    speed_points = 0.0

    # TODO 3: points for calm driving, but ONLY if every waypoint was reached (otherwise 0).
    # 20 points with no reversals, minus 2 points for each reversal, never below 0.
    calm_points = 0.0

    return reach_points + speed_points + calm_points

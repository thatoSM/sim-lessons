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
    reach_points = 50.0 * reached / total

    all_reached = reached >= total  # WHY the condition: otherwise 'drive fast and skip the corners' wins
    speed_points = min(30.0, 30.0 * ideal_time_s / time_s) if all_reached and time_s > 0 else 0.0

    calm_points = max(0.0, 20.0 - 2.0 * turn_reversals) if all_reached else 0.0

    return reach_points + speed_points + calm_points

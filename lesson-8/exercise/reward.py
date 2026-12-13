"""Lesson 8 exercise: write the reward. The robot learns whatever you pay it for.

Check it with:  python3 check_exercise.py     (about 30 seconds)
"""


def reward_fn(old_dist, new_dist, w):
    """old_dist / new_dist: metres to the goal before and after this step. w: turn rate (rad/s)."""
    reward = 0.0
    # TODO 1: pay for progress. Getting closer (old_dist > new_dist) must give a positive reward.
    #         Try 10.0 * (old_dist - new_dist). Why multiply? Per step the gain is only a few millimetres.
    # TODO 2: charge a small fixed cost every step (try 0.01) so that being slow costs something.
    # TODO 3: charge a small cost for turning hard: 0.01 * abs(w). Then try 0.0 and 0.5 and rerun
    #         check_exercise.py. What changes in the "jerk" number it prints?
    return reward

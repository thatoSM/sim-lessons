"""Lesson 14 exercise: slow down smoothly near an obstacle, instead of a hard stop.

The firmware stops forward driving below 15 cm. Better: full speed beyond 40 cm, then slow down in a
straight line to zero at 15 cm. Fill in the TODOs, check with `python3 check_exercise.py`, then write the
same thing in C++ in the Wokwi sketch (the doc shows where).
"""

STOP_CM = 15
SLOW_CM = 40


def limit_speed(distance_cm, speed_mm_s):
    """Return the speed (mm/s) the board should really use.

    distance_cm: distance to the obstacle ahead
    speed_mm_s:  what the PC asked for (negative = backwards)
    """
    # TODO 1: driving backwards (speed 0 or below) is always allowed: return speed_mm_s unchanged.

    # TODO 2: at STOP_CM or closer, return 0.

    # TODO 3: at SLOW_CM or farther, return speed_mm_s unchanged. In between, scale it:
    # factor = (distance_cm - STOP_CM) / (SLOW_CM - STOP_CM), and return speed_mm_s * factor.
    return speed_mm_s

"""Lesson 15: the named places, as (x, y) on the Lesson 6 map. Nobody, not even the AI, gives coordinates.

tests/test_places.py checks that every place is on free floor with 0.5 m to spare.
"""
PLACES = {
    'home': (-3.0, -2.0),     # where the robot starts
    'kitchen': (3.0, 2.0),
    'bedroom': (-3.5, 2.5),
    'lounge': (3.5, -2.5),
    'bathroom': (1.0, 2.8),
    'garage': (0.0, -2.8),
}

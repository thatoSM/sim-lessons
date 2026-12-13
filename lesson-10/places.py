"""Lesson 10: the named places the robot may be sent to. Coordinates are on the Lesson 6 map (metres).

The language model never sees or invents coordinates: it can only name a place from this table.
tests/test_safety.py checks that every place is on free floor with 0.5 m to spare.
"""

PLACES = {
    'home': (-3.0, -2.0),      # where the robot spawns
    'kitchen': (3.0, 2.0),     # top right
    'workshop': (-3.5, 3.0),   # top left
    'lab': (3.5, -2.5),        # bottom right
    'charger': (0.0, -3.0),    # bottom middle
}


def normalise(name):
    """'The Kitchen ' -> 'kitchen', 'front door' -> 'front_door'. Only so people can type naturally."""
    text = str(name).strip().lower()
    if text.startswith('the '):
        text = text[4:]
    return text.replace(' ', '_')

"""Lesson 15: the SHORT list of things the robot may do. Plain data, nothing else.

The AI is told about exactly these functions (ai.py builds them from this table), and your checker
(exercise/checker.py) enforces exactly this table. There is no action that sets a wheel speed.
"""
from places import PLACES

MAX_STEPS = 5      # a longer plan is more likely a mistake than a wish
MAX_SAY_CHARS = 200

# 'type' is one of: place (a name in PLACES), number (with 'min' and 'max'), text (with 'max_len').
ACTIONS = {
    'go_to': {'doc': 'Drive to a named place on the map.',
              'params': {'place': {'type': 'place', 'choices': sorted(PLACES)}}},
    'stop': {'doc': 'Stop moving and drop the rest of the plan.', 'params': {}},
    'turn': {'doc': 'Turn on the spot. Positive degrees = left, negative = right.',
             'params': {'degrees': {'type': 'number', 'min': -360.0, 'max': 360.0}}},
    'come_back': {'doc': 'Drive back to where the robot started (where the person is).', 'params': {}},
    'say': {'doc': 'Say a short sentence to the person.',
            'params': {'text': {'type': 'text', 'max_len': MAX_SAY_CHARS}}},
}

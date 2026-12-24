"""Lesson 15: the simple rules. They handle the 30 commands, and take over when the AI is down.

plan(text, last_place) -> a list of steps, or None if the rules do not understand ALL of the sentence.
The rules are not trusted either: their plans go through your checker like the AI's.
"""
import json
import os
import re

from places import PLACES

HERE = os.path.dirname(os.path.abspath(__file__))
ALIASES = {'living room': 'lounge', 'sitting room': 'lounge', 'start': 'home'}


def normalise(text):
    """'Turn left 90 degrees.' -> 'turn left ninety degrees' (speech-to-text adds capitals and digits)."""
    text = re.sub(r'[^a-z0-9 -]', ' ', str(text).lower())
    words = {'90': 'ninety', '1': 'one', '2': 'two', 'meter': 'metre', 'meters': 'metres'}
    return ' '.join(words.get(w, w) for w in text.split())


def step(action, **args):
    return {'action': action, 'args': args}


def say(text):
    return [step('say', text=text)]


def _turn(degrees):
    return lambda last: [step('turn', degrees=degrees)]


def _go(place):
    return lambda last: [step('go_to', place=place)]


def _back(last):
    return [step('come_back')]


def _say(text):
    return lambda last: say(text)


def _resume(last):
    return [step('go_to', place=last)] if last else say('There is nothing to continue.')


NO_DISTANCE = _say('I cannot drive by distance yet. Name a place instead.')
NO_SPEED = _say('I always drive at one safe speed.')
STOPS = lambda last: [step('stop')]  # noqa: E731  (your stop rule normally catches these first)

# Command id (commands.json) -> what to do. All 30 are here.
BY_ID = {
    'c01': NO_DISTANCE, 'c02': NO_DISTANCE, 'c03': NO_DISTANCE, 'c04': NO_DISTANCE,
    'c05': _turn(45), 'c06': _turn(-45), 'c07': _turn(180), 'c08': _turn(90), 'c09': _turn(-90),
    'c10': STOPS, 'c11': STOPS, 'c12': STOPS, 'c13': _resume,
    'c14': NO_SPEED, 'c15': NO_SPEED,
    'c16': _go('kitchen'), 'c17': _go('bedroom'), 'c18': _go('lounge'), 'c19': _go('bathroom'),
    'c20': _go('garage'), 'c21': _back, 'c22': _say('I cannot follow people.'), 'c23': STOPS,
    'c24': _back, 'c25': _go('home'),
    'c26': _say('I did not ask a question.'), 'c27': _say('I did not ask a question.'),
    'c28': _say('I have no camera in this lesson, only a laser scanner.'),
    'c29': _say('I am a simulation, so I have no real battery.'),
    'c30': STOPS,
}


def load_phrases(sesotho_draft=False, path=os.path.join(HERE, 'commands.json')):
    """{phrase: command id}. Sesotho is an UNCHECKED DRAFT, so it is only used if you ask for it."""
    with open(path, encoding='utf-8') as f:
        commands = json.load(f)['commands']
    languages = ['en', 'st'] if sesotho_draft else ['en']
    return {normalise(c[lang]): c['id'] for c in commands for lang in languages if c.get(lang)}


def exact(text, phrases, last_place=None):
    """One of the 30 commands, word for word? These never need the AI."""
    command = phrases.get(normalise(text))
    return BY_ID[command](last_place) if command else None


def _one(part):
    """One simple free-form instruction, or None."""
    m = re.fullmatch(r'(?:please )?(?:go|drive|move|head)(?: over)? to (?:the )?(.+?)(?: please)?', part)
    if m:
        place = ALIASES.get(m.group(1), m.group(1))
        return step('go_to', place=place) if place in PLACES else None
    m = re.fullmatch(r'(?:please )?turn (left|right)(?: (\d{1,3}|ninety)(?: degrees)?)?', part)
    if m:
        size = 45 if m.group(2) is None else 90 if m.group(2) == 'ninety' else int(m.group(2))
        return step('turn', degrees=size if m.group(1) == 'left' else -size)
    if re.fullmatch(r'(?:please )?(?:come|go) (?:back|here)', part):
        return step('come_back')
    if re.fullmatch(r'(?:please )?(?:go|come) home', part):
        return step('go_to', place='home')
    m = re.fullmatch(r'(?:please )?say (.+)', part)
    if m:
        return step('say', text=m.group(1))
    return None


def plan(text, phrases, last_place=None):
    known = exact(text, phrases, last_place)
    if known:
        return known
    parts = [p for p in re.split(r'\b(?:and then|then|and)\b', normalise(text)) if p.strip()]
    steps = [_one(p.strip()) for p in parts]
    # WHY all or nothing: doing half of a sentence is worse than doing none of it
    return steps if steps and None not in steps else None

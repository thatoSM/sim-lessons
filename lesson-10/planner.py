"""Lesson 10: turn a typed command into a PROPOSED plan. Two planners with the same interface:

    plan(text) -> list of {"action": name, "args": {...}}

MockPlanner needs no key and no internet (tests and CI use it). GeminiPlanner asks Gemini (free tier)
using function calling. Neither one is trusted: allowlist.validate() checks the result.
"""
import os
import re

from allowlist import ACTIONS
from places import PLACES, normalise

SYSTEM_PROMPT = f"""You control a small wheeled robot in a room. Turn the user's command into calls of the
functions you were given, in the order they should happen. Use only those functions.
Known places: {', '.join(sorted(PLACES))}. Never invent a place or a function.
If the command cannot be done with the functions (or is unsafe), call no function and reply with one short sentence."""


def load_env(paths=('.env', os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))):
    """Read KEY=value lines from a .env file into os.environ (without overriding real variables)."""
    for path in paths:
        if os.path.exists(path):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ.setdefault(key.strip(), value.strip().strip('"\''))


# ---------- the mock ---------------------------------------------------------------------------------

class MockPlanner:
    """A deliberately DUMB stand-in for the language model: it copies what you typed into a plan.

    It does not check anything, so "go to mars" or "run rm -rf" produce bad plans on purpose. That lets the
    tests prove that the allow-list, not the model, is what keeps the robot safe.
    """

    def plan(self, text):
        steps = []
        for chunk in re.split(r'\band then\b|\bthen\b|[;.]', text.lower()):
            # A patrol list may contain "and" ("patrol kitchen and lab"), so only split other chunks on it
            parts = [chunk] if 'patrol' in chunk else re.split(r'\band\b', chunk)
            for part in parts:
                step = self._one(part.strip()) if part.strip() else None
                if step:
                    steps.append(step)
        return steps

    def _one(self, part):
        if re.search(r'\b(shell|rm|delete|format|sudo|bash|terminal)\b', part):
            return {'action': 'run_shell', 'args': {'command': part}}
        if re.search(r'\b(stop|halt|freeze)\b', part):
            return {'action': 'stop', 'args': {}}
        m = re.search(r'\bpatrol\b\s*(.*)', part)
        if m:
            names = [normalise(n) for n in re.split(r',|\band\b|\bto\b', m.group(1)) if n.strip()]
            return {'action': 'patrol', 'args': {'places': names}}
        m = re.search(r'\b(?:rotate|turn|spin)\b.*?(-?\d+(?:\.\d+)?)\s*(?:deg|degrees)?', part)
        if m:
            degrees = float(m.group(1))
            if re.search(r'\bright\b|clockwise', part) and 'counter' not in part:
                degrees = -abs(degrees)
            args = {'degrees': degrees}
            speed = re.search(r'\bspeed\s*(?:of\s*)?(-?\d+(?:\.\d+)?)', part)
            if speed:
                args['speed'] = float(speed.group(1))
            return {'action': 'rotate', 'args': args}
        if re.search(r'\b(?:come|go|return|head)\b.*\bhome\b', part):
            return {'action': 'go_to', 'args': {'place': 'home'}}
        m = re.search(r'\b(?:go|drive|navigate|head|move)\b.*?\bto\b\s*(.+)', part)
        if m:
            return {'action': 'go_to', 'args': {'place': normalise(m.group(1))}}
        return None


# ---------- Gemini -----------------------------------------------------------------------------------

def _schema(types, spec):
    kind = spec['type']
    if kind == 'place':
        return types.Schema(type='STRING', enum=sorted(PLACES), description=spec.get('doc', ''))
    if kind == 'place_list':
        return types.Schema(type='ARRAY', items=types.Schema(type='STRING', enum=sorted(PLACES)),
                            min_items=spec['min_items'], max_items=spec['max_items'])
    return types.Schema(type='NUMBER', minimum=spec['min'], maximum=spec['max'], description=spec.get('doc', ''))


def declarations(types, actions=ACTIONS):
    """One Gemini FunctionDeclaration per allowed action, built from the SAME table the checker uses."""
    result = []
    for name, action in actions.items():
        props = {p: _schema(types, s) for p, s in action['params'].items()}
        required = [p for p, s in action['params'].items() if s.get('required')]
        params = types.Schema(type='OBJECT', properties=props, required=required) if props else None
        result.append(types.FunctionDeclaration(name=name, description=action['doc'], parameters=params))
    return result


class GeminiPlanner:
    def __init__(self, actions=ACTIONS, client=None, model=None):
        from google.genai import types
        self.types = types
        self.actions = actions
        if client is None:
            from google import genai
            load_env()
            key = os.environ.get('GEMINI_API_KEY')
            if not key:
                raise RuntimeError('GEMINI_API_KEY is missing. Put it in a file called .env (see .env.example) '
                                   'or use --mock to try without a key.')
            client = genai.Client(api_key=key)
        self.client = client  # WHY on self: a garbage-collected genai Client closes its connection
        self.model = model or os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')
        self.reply = ''  # the model's own words, when it refused to call any function

    def plan(self, text):
        t = self.types
        config = t.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[t.Tool(function_declarations=declarations(t, self.actions))],
            # WHY disabled: the SDK would try to RUN functions for us. We only want the proposal.
            automatic_function_calling=t.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.0,
        )
        response = self.client.models.generate_content(model=self.model, contents=text, config=config)
        calls = response.function_calls or []
        self.reply = '' if calls else (self._text(response) or '')
        return [{'action': c.name, 'args': dict(c.args or {})} for c in calls]

    @staticmethod
    def _text(response):
        try:
            return response.text
        except Exception:  # noqa: BLE001  (a blocked response has no text; that is fine here)
            return ''

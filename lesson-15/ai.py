"""Lesson 15: the AI planner (Gemini free tier). It only PROPOSES a plan; your checker decides.

think() tries: the 30 commands (no AI) -> the AI -> the simple rules if the AI is down.
"""
import os

import rules
from actions import ACTIONS, MAX_SAY_CHARS
from places import PLACES

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = f"""You plan for a small wheeled robot in a house. Answer the person's request by calling the
functions you were given, in order. Known places: {', '.join(sorted(PLACES))}. Never invent a place or a
function. If the request cannot be done with these functions, or is unsafe, call only `say` and explain in
one short sentence."""


def load_key(path=os.path.join(HERE, '.env')):
    """Read GEMINI_API_KEY from lesson-15/.env (never committed) if it is not already set."""
    if not os.environ.get('GEMINI_API_KEY') and os.path.exists(path):
        with open(path, encoding='utf-8-sig') as f:  # WHY -sig: Windows Notepad may add a hidden mark
            for line in f:
                key, found, value = line.strip().partition('=')
                if found and key in ('GEMINI_API_KEY', 'GEMINI_MODEL'):
                    os.environ.setdefault(key, value.strip().strip('"\''))
    return os.environ.get('GEMINI_API_KEY')


def declarations(types):
    """One function per action, built from the SAME table the checker uses."""
    result = []
    for name, action in ACTIONS.items():
        props = {}
        for pname, spec in action['params'].items():
            if spec['type'] == 'place':
                props[pname] = types.Schema(type='STRING', enum=spec['choices'])
            elif spec['type'] == 'number':
                props[pname] = types.Schema(type='NUMBER', minimum=spec['min'], maximum=spec['max'])
            else:
                props[pname] = types.Schema(type='STRING', description=f'at most {spec["max_len"]} characters')
        params = types.Schema(type='OBJECT', properties=props, required=list(props)) if props else None
        result.append(types.FunctionDeclaration(name=name, description=action['doc'], parameters=params))
    return result


class Gemini:
    def __init__(self, client=None):
        from google import genai
        from google.genai import types
        self.types = types
        if client is None:
            key = load_key()
            if not key:
                raise RuntimeError('no GEMINI_API_KEY in lesson-15/.env')
            # WHY 10000 ms: the shortest time limit the Gemini API accepts
            client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=10_000))
        self.client = client  # WHY on self: a garbage-collected genai Client closes its connection
        self.model = os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')

    def plan(self, text):
        t = self.types
        config = t.GenerateContentConfig(
            system_instruction=PROMPT,
            tools=[t.Tool(function_declarations=declarations(t))],
            # WHY disabled: the SDK must never run anything itself, we only want the proposal
            automatic_function_calling=t.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.0,
        )
        response = self.client.models.generate_content(model=self.model, contents=text, config=config)
        calls = response.function_calls or []
        if calls:
            return [{'action': c.name, 'args': dict(c.args or {})} for c in calls]
        return rules.say((response.text or 'I cannot do that.')[:MAX_SAY_CHARS])


def think(text, ai, phrases, last_place=None):
    """Return (plan or None, who made it)."""
    known = rules.exact(text, phrases, last_place)
    if known:
        return known, 'the 30 commands'
    if ai:
        try:
            return ai.plan(text), 'the AI'
        except Exception as e:  # noqa: BLE001  (no internet, no quota, bad key: the rules take over)
            print(f'The AI is down ({type(e).__name__}); using the simple rules.')
    return rules.plan(text, phrases, last_place), 'the simple rules'

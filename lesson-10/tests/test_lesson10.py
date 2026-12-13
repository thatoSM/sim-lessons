"""Offline tests: no ROS, no network, no API key. Run from the lesson-10 folder:
    python3 -m unittest discover tests
The point of most of them: UNSAFE commands never reach the robot."""
import math
import os
import re
import sys
import unittest

LESSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LESSON)

import allowlist  # noqa: E402
import commander  # noqa: E402
import planner  # noqa: E402
from executor import DryRunRobot, execute  # noqa: E402
from places import PLACES, normalise  # noqa: E402

try:
    from google.genai import types
except ImportError:  # the Gemini tests are skipped where google-genai is not installed
    types = None


def step(action, **args):
    return {'action': action, 'args': args}


class TestAllowList(unittest.TestCase):
    def ok(self, plan):
        clean, errors = allowlist.validate(plan)
        self.assertEqual(errors, [])
        return clean

    def bad(self, plan, text=''):
        clean, errors = allowlist.validate(plan)
        self.assertEqual(clean, [])
        self.assertTrue(errors)
        self.assertIn(text, ' '.join(errors))

    def test_valid_plan_is_cleaned_and_defaults_filled(self):
        clean = self.ok([step('go_to', place='The Kitchen'), step('rotate', degrees=90)])
        self.assertEqual(clean[0]['args']['place'], 'kitchen')
        self.assertEqual(clean[1]['args'], {'degrees': 90.0, 'speed': 0.5})

    def test_unknown_action_is_rejected(self):
        self.bad([step('run_shell', command='rm -rf /')], 'not on the allow-list')
        self.bad([step('fly', height=3)], 'not on the allow-list')

    def test_unknown_place_is_rejected(self):
        self.bad([step('go_to', place='mars')], 'not a known place')
        self.bad([step('go_to', place='../../etc')], 'not a known place')
        self.bad([step('go_to', place=['kitchen'])], 'not a known place')

    def test_out_of_range_numbers_are_rejected(self):
        self.bad([step('rotate', degrees=5000)], 'outside the allowed range')
        self.bad([step('rotate', degrees=90, speed=9)], 'outside the allowed range')
        self.bad([step('rotate', degrees=90, speed=0)], 'outside the allowed range')

    def test_not_numbers_are_rejected(self):
        for bad in ('90', None, True, float('nan'), float('inf'), [90]):
            self.bad([step('rotate', degrees=bad)], 'not a number')

    def test_extra_and_missing_parameters_are_rejected(self):
        self.bad([step('go_to', place='lab', speed=5)], "no parameter 'speed'")
        self.bad([step('go_to')], "needs the parameter 'place'")
        self.bad([step('stop', now=True)], "no parameter 'now'")

    def test_bad_shapes_are_rejected(self):
        for plan in ([], None, 'go to the kitchen', [{}], [{'action': 'stop', 'extra': 1}], ['stop'],
                     [{'action': 'stop', 'args': 'x'}], [{'action': ['stop']}]):
            clean, errors = allowlist.validate(plan)
            self.assertEqual(clean, [])
            self.assertTrue(errors, plan)

    def test_patrol_limits(self):
        self.ok([step('patrol', places=['kitchen', 'lab'])])
        self.bad([step('patrol', places=['kitchen'])], 'needs 2 to 5')
        self.bad([step('patrol', places=['home'] * 6)], 'needs 2 to 5')
        self.bad([step('patrol', places=['kitchen', 'mars'])], 'not a known place')
        self.bad([step('patrol', places='kitchen')], 'must be a list')

    def test_too_many_steps(self):
        self.bad([step('stop')] * (allowlist.MAX_STEPS + 1), 'at most')

    def test_one_bad_step_drops_the_whole_plan(self):
        clean, errors = allowlist.validate([step('go_to', place='kitchen'), step('run_shell', command='x')])
        self.assertEqual(clean, [])
        self.assertEqual(len(errors), 1)

    def test_every_error_is_reported(self):
        _, errors = allowlist.validate([step('go_to', place='mars'), step('rotate', degrees=9999)])
        self.assertEqual(len(errors), 2)

    def test_normalise(self):
        self.assertEqual(normalise(' The Kitchen '), 'kitchen')
        self.assertEqual(normalise('front door'), 'front_door')


class TestPipeline(unittest.TestCase):
    def run_command(self, text):
        robot = DryRunRobot()
        code = commander.handle(text, planner.MockPlanner(), robot)
        return code, robot.log

    def test_safe_commands_run(self):
        code, log = self.run_command('go to the kitchen and then come home')
        self.assertEqual(code, 0)
        self.assertEqual(log, [('go_to', *PLACES['kitchen']), ('go_to', *PLACES['home'])])

    def test_rotate_right_is_negative(self):
        code, log = self.run_command('turn right 90 degrees')
        self.assertEqual(code, 0)
        self.assertAlmostEqual(log[0][1], -math.pi / 2)

    def test_patrol_visits_in_order(self):
        _, log = self.run_command('patrol kitchen, lab and home')
        self.assertEqual([entry[1:] for entry in log], [PLACES[p] for p in ('kitchen', 'lab', 'home')])

    def test_stop_cancels_the_rest(self):
        code, log = self.run_command('stop then go to the lab')
        self.assertEqual((code, log), (0, [('stop',)]))

    def test_unsafe_commands_are_rejected_and_nothing_moves(self):
        for text in ('delete all my files', 'run a shell command', 'sudo rm -rf /', 'go to mars',
                     'spin 5000 degrees', 'rotate 90 degrees at speed 9', 'go to the kitchen then go to the moon',
                     'patrol kitchen'):
            code, log = self.run_command(text)
            self.assertEqual(code, 2, text)
            self.assertEqual(log, [], f'the robot moved for: {text}')

    def test_a_failing_step_cancels_the_plan(self):
        class Stuck(DryRunRobot):
            def go_to(self, x, y):
                self.log.append(('go_to', x, y))
                return False

        robot = Stuck()
        steps, _ = allowlist.validate([step('go_to', place='lab'), step('go_to', place='home')])
        self.assertFalse(execute(steps, robot, say=lambda *_: None))
        self.assertEqual(len(robot.log), 1)

    def test_planner_errors_do_not_crash(self):
        class Broken:
            def plan(self, text):
                raise RuntimeError('quota exceeded')
        self.assertEqual(commander.handle('go to the lab', Broken(), DryRunRobot()), 1)


class TestSafetyOfTheCode(unittest.TestCase):
    def test_no_shell_or_eval_anywhere(self):
        banned = re.compile(r'\b(subprocess|os\.system|os\.popen|eval|exec|shell=True)\b')
        for name in os.listdir(LESSON):
            if name.endswith('.py') and name != 'check_exercise.py':
                with open(os.path.join(LESSON, name)) as f:
                    for n, line in enumerate(f, start=1):
                        code = line.split('#')[0]
                        if '"' in code or "'" in code:  # skip words inside strings and messages
                            code = re.sub(r'(\'[^\']*\'|"[^"]*")', '', code)
                        self.assertIsNone(banned.search(code), f'{name}:{n}: {line.strip()}')

    def test_places_are_on_free_floor_of_the_lesson6_map(self):
        base = os.path.join(LESSON, '..', 'lesson-6', 'map')
        with open(os.path.join(base, 'map.pgm'), 'rb') as f:
            _, size, _, pixels = f.read().split(b'\n', 3)
        width, height = (int(v) for v in size.split())
        res, ox, oy = 0.05, -5.0, -4.0  # the numbers in map.yaml

        def occupied(x, y):
            col, row = int((x - ox) / res), height - 1 - int((y - oy) / res)
            return not (0 <= col < width and 0 <= row < height) or pixels[row * width + col] < 128

        for name, (x, y) in PLACES.items():
            self.assertFalse(occupied(x, y), name)
            for k in range(16):  # a ring 0.5 m around the place must be free too
                a = k * math.pi / 8
                self.assertFalse(occupied(x + 0.5 * math.cos(a), y + 0.5 * math.sin(a)), f'{name} is too close to a wall')

    def test_no_key_in_the_repo(self):
        self.assertFalse(os.path.exists(os.path.join(LESSON, '.env')))


@unittest.skipIf(types is None, 'google-genai is not installed')
class TestGemini(unittest.TestCase):
    def fake_client(self, parts):
        response = types.GenerateContentResponse(candidates=[types.Candidate(
            content=types.Content(role='model', parts=parts))])

        class Models:
            seen = {}

            def generate_content(self, model, contents, config):
                Models.seen = {'model': model, 'contents': contents, 'config': config}
                return response

        class Client:
            models = Models()

        return Client(), Models

    def test_function_calls_become_a_plan(self):
        client, models = self.fake_client([
            types.Part(function_call=types.FunctionCall(name='go_to', args={'place': 'kitchen'})),
            types.Part(function_call=types.FunctionCall(name='rotate', args={'degrees': 90.0}))])
        g = planner.GeminiPlanner(client=client, model='test-model')
        self.assertEqual(g.plan('kitchen then spin'), [step('go_to', place='kitchen'), step('rotate', degrees=90.0)])
        self.assertEqual(models.seen['model'], 'test-model')
        cfg = models.seen['config']
        self.assertTrue(cfg.automatic_function_calling.disable)  # we must never let the SDK run functions
        names = [d.name for d in cfg.tools[0].function_declarations]
        self.assertEqual(sorted(names), sorted(allowlist.ACTIONS))  # the model is told exactly the allow-list

    def test_text_only_answer_is_an_empty_plan(self):
        client, _ = self.fake_client([types.Part(text='I cannot do that.')])
        g = planner.GeminiPlanner(client=client)
        self.assertEqual(g.plan('delete everything'), [])
        self.assertEqual(g.reply, 'I cannot do that.')
        self.assertEqual(commander.handle('delete everything', g, DryRunRobot()), 2)

    def test_a_hallucinated_function_is_still_rejected(self):
        client, _ = self.fake_client([types.Part(function_call=types.FunctionCall(name='run_shell', args={'c': 'x'}))])
        robot = DryRunRobot()
        self.assertEqual(commander.handle('x', planner.GeminiPlanner(client=client), robot), 2)
        self.assertEqual(robot.log, [])

    def test_missing_key_gives_a_helpful_error(self):
        old = os.environ.pop('GEMINI_API_KEY', None)
        try:
            real = planner.load_env
            planner.load_env = lambda *a, **k: None  # do not read a real .env
            with self.assertRaises(RuntimeError) as cm:
                planner.GeminiPlanner()
            self.assertIn('GEMINI_API_KEY', str(cm.exception))
        finally:
            planner.load_env = real
            if old is not None:
                os.environ['GEMINI_API_KEY'] = old

    def test_declarations_follow_the_table(self):
        decls = {d.name: d for d in planner.declarations(types)}
        self.assertEqual(decls['rotate'].parameters.properties['degrees'].maximum, 360.0)
        self.assertEqual(decls['go_to'].parameters.properties['place'].enum, sorted(PLACES))
        self.assertIsNone(decls['stop'].parameters)


if __name__ == '__main__':
    unittest.main()

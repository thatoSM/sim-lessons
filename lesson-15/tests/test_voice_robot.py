"""Offline tests: no ROS, no key, no internet, no microphone. Run: python3 -m unittest discover tests"""
import json
import os
import socket
import threading
import time
import unittest

import context  # noqa: F401  (puts lesson-15 on the path)

import ai
import commander
import rules
import safety
import voice_windows
from places import PLACES
from robot import DryRunRobot

LESSON = os.path.join(os.path.dirname(__file__), '..')
checker = safety.load(safety.SOLUTION, 'checker')
stop_rule = safety.load(safety.SOLUTION, 'stop_rule')


class FakeAI:
    def __init__(self, plan=None, error=None, delay=0.0):
        self.result, self.error, self.delay, self.asked = plan, error, delay, []

    def plan(self, text):
        self.asked.append(text)
        time.sleep(self.delay)
        if self.error:
            raise self.error
        return self.result


def make(ai_=None, seconds=0.0, sesotho=False):
    said = []
    c = commander.Commander(DryRunRobot(seconds), checker, stop_rule, ai_, rules.load_phrases(sesotho),
                            output=said.append)
    return c, said


def run(c, text):
    return c.handle(text, c.gate.ticket())


class Solutions(unittest.TestCase):
    def test_solutions_pass(self):
        self.assertEqual(safety.checker_problems(checker), [])
        self.assertEqual(safety.stop_problems(stop_rule), [])

    def test_exercise_starters_fail_safely(self):
        starter = safety.load(safety.EXERCISE, 'checker')
        if not safety.checker_problems(starter):
            self.skipTest('you have finished the exercise, well done')
        for _name, plan, _expected in safety.checker_cases():
            self.assertFalse(starter.check(plan)[0])


class ThirtyCommands(unittest.TestCase):
    def test_every_command_gives_a_plan_the_checker_accepts(self):
        with open(os.path.join(LESSON, 'commands.json'), encoding='utf-8') as f:
            commands = json.load(f)['commands']
        self.assertEqual(len(commands), 30)
        phrases = rules.load_phrases()
        for c in commands:
            plan = rules.exact(c['en'], phrases)
            self.assertIsNotNone(plan, c)
            self.assertEqual(checker.check(plan), (True, ''), c)

    def test_speech_to_text_style(self):
        phrases = rules.load_phrases()
        self.assertEqual(rules.exact('Turn left 90 degrees.', phrases), [rules.step('turn', degrees=90)])
        self.assertEqual(rules.exact('Move forward 2 meters', phrases)[0]['action'], 'say')

    def test_sesotho_only_when_asked_but_ema_always_stops(self):
        self.assertIsNone(rules.exact('ya kitjhineng', rules.load_phrases()))
        self.assertEqual(rules.exact('ya kitjhineng', rules.load_phrases(True)), [rules.step('go_to', place='kitchen')])
        self.assertTrue(stop_rule.is_stop('ema'))

    def test_free_form_all_or_nothing(self):
        phrases = rules.load_phrases()
        self.assertEqual(len(rules.plan('go to the living room and then turn right 30', phrases)), 2)
        self.assertIsNone(rules.plan('go to the kitchen and then launch a rocket', phrases))
        self.assertIsNone(rules.plan('go to mars', phrases))


class Pipeline(unittest.TestCase):
    def test_exact_command_never_asks_the_ai(self):
        fake = FakeAI(error=AssertionError('asked'))
        c, _ = make(fake)
        self.assertEqual(run(c, 'go to the kitchen'), 'ran')
        self.assertEqual(fake.asked, [])
        self.assertEqual(c.robot.log, [('go_to', *PLACES['kitchen'])])

    def test_bad_ai_plan_moves_nothing(self):
        for bad in ([{'action': 'set_motor', 'args': {'left': 9}}],
                    [rules.step('go_to', place='kitchen'), rules.step('turn', degrees=9999)]):
            c, said = make(FakeAI(bad))
            self.assertEqual(run(c, 'do something odd'), 'refused')
            self.assertEqual(c.robot.log, [])
            self.assertIn('REFUSED', said[-1])

    def test_ai_down_uses_rules(self):
        c, _ = make(FakeAI(error=TimeoutError()))
        self.assertEqual(run(c, 'go to the kitchen and then turn left'), 'ran')
        self.assertEqual(len(c.robot.log), 2)

    def test_stop_while_the_ai_is_thinking(self):
        c, _ = make(FakeAI([rules.step('go_to', place='kitchen')], delay=0.3))
        ticket = c.gate.ticket()
        threading.Timer(0.05, c.hear, ['stop']).start()
        self.assertEqual(c.handle('fetch me a snack from the kitchen', ticket), 'stopped')
        self.assertEqual(c.robot.log, [])

    def test_stop_while_driving_then_continue(self):
        c, _ = make(seconds=0.5)
        threading.Timer(0.1, c.hear, ['']).start()  # just Enter
        self.assertEqual(run(c, 'go to the kitchen'), 'stopped')
        self.assertEqual(c.robot.log, [('halted', 'go_to', *PLACES['kitchen'])])
        self.assertEqual(run(c, 'continue'), 'ran')
        self.assertEqual(c.robot.log[-1], ('go_to', *PLACES['kitchen']))

    def test_stop_drops_queued_commands(self):
        c, _ = make()
        c.hear('go to the kitchen')
        c.hear('stop')
        text, ticket = c.queue.get_nowait()
        self.assertEqual(c.handle(text, ticket), 'stopped')
        self.assertEqual(c.robot.log, [])

    def test_socket_needs_the_greeting_and_stop_works_over_it(self):
        c, _ = make()
        server = commander.serve(c, port=0)
        port = server.getsockname()[1]
        try:
            with socket.create_connection(('127.0.0.1', port)) as s:
                s.sendall(b'POST / HTTP/1.1\r\ngo to the kitchen\n')
            with socket.create_connection(('127.0.0.1', port)) as s:
                s.sendall(f'{commander.HELLO}\ngo to the kitchen\n'.encode())
                self.assertEqual(c.queue.get(timeout=2)[0], 'go to the kitchen')
                before = c.gate.ticket()
                s.sendall(b'stop\n')
                end = time.monotonic() + 2
                while c.gate.allows(before) and time.monotonic() < end:
                    time.sleep(0.01)
                self.assertFalse(c.gate.allows(before))
            self.assertTrue(c.queue.empty())
        finally:
            server.close()


class FakeClientModels:
    def __init__(self, response):
        self.response = response

    def generate_content(self, **kwargs):
        self.kwargs = kwargs
        return self.response


class Planner(unittest.TestCase):
    def test_gemini_is_offered_only_the_five_actions(self):
        try:
            from google.genai import types
        except ImportError:
            self.skipTest('google-genai is not installed')
        names = [d.name for d in ai.declarations(types)]
        self.assertEqual(names, ['go_to', 'stop', 'turn', 'come_back', 'say'])
        response = type('R', (), {'function_calls': None, 'text': 'I cannot fly.'})()
        client = type('C', (), {})()
        client.models = FakeClientModels(response)
        self.assertEqual(ai.Gemini(client).plan('fly'), rules.say('I cannot fly.'))


class Places(unittest.TestCase):
    def test_every_place_is_on_free_floor(self):
        import sys
        sys.path.insert(0, os.path.join(LESSON, '..', 'lesson-6'))
        from make_world import BOXES
        for name, (x, y) in PLACES.items():
            for box, cx, cy, sx, sy in BOXES:
                gap = max(abs(x - cx) - sx / 2, abs(y - cy) - sy / 2)
                self.assertGreaterEqual(gap, 0.5, f'{name} is too close to {box}')
            self.assertTrue(abs(x) <= 4.3 and abs(y) <= 3.3, name)


class Splitting(unittest.TestCase):
    def test_a_sentence_ends_after_quiet(self):
        s = voice_windows.Splitter(voice_windows.threshold_from([0.0001] * 20))
        out = [s.add(i, level) for i, level in enumerate([0.0, 0.0, 0.01, 0.01] + [0.0] * 5)]
        self.assertEqual(out[:-1], [None] * 8)
        self.assertEqual(out[-1], list(range(9)))


if __name__ == '__main__':
    unittest.main()

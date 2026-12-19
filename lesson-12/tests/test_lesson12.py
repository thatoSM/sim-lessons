"""Offline tests: no ROS, no Gazebo, no Ollama, no GPU. Run from lesson-12: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LESSON = os.path.dirname(HERE)
sys.path.insert(0, LESSON)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import capped_run  # noqa: E402
import evolve  # noqa: E402
import guard  # noqa: E402
import metrics  # noqa: E402
import robot_sim  # noqa: E402
from fake_ollama import FakeOllama  # noqa: E402
from ollama_client import LLMError, OllamaClient  # noqa: E402

FOLLOWER = os.path.join(LESSON, 'follower.py')
with open(FOLLOWER) as _f:
    TEMPLATE = _f.read()


def with_block(block):
    before, _, after = evolve.split_template(TEMPLATE)
    return before + block + after


def write_tmp(text):
    f = tempfile.NamedTemporaryFile('w', suffix='.py', delete=False)
    f.write(text)
    f.close()
    return f.name


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


class ScoreTests(unittest.TestCase):
    def test_baseline_is_good_but_not_perfect(self):
        r = robot_sim.evaluate_file(FOLLOWER)
        self.assertEqual((r['reached'], r['of']), (4, 4))
        self.assertTrue(80 < r['score'] < 95, r)

    def test_same_file_same_score(self):
        self.assertEqual(robot_sim.evaluate_file(FOLLOWER), robot_sim.evaluate_file(FOLLOWER))

    def test_claiming_reached_does_not_help(self):
        # WHY: the scorer must judge from the robot's position, or evolution would learn to cheat
        liar = write_tmp(with_block(
            'class Controller:\n    def __init__(self, waypoints): pass\n'
            '    def update(self, x, y, yaw, dt): return 0.0, 0.0, True\n'))
        self.assertEqual(robot_sim.evaluate_file(liar)['reached'], 0)
        self.assertEqual(robot_sim.evaluate_file(liar)['score'], 0.0)

    def test_speed_is_clamped(self):
        fast = write_tmp(with_block(
            'class Controller:\n    def __init__(self, waypoints): pass\n'
            '    def update(self, x, y, yaw, dt): return 100.0, 0.0, False\n'))
        r = robot_sim.run_once(robot_sim.load_follower(fast), 'short', 1)
        # 60 s at no more than 0.4 m/s is at most 24 m (and it only goes straight)
        self.assertLessEqual(r['driven_m'], 24.5)

    def test_nan_and_text_commands_are_ignored(self):
        self.assertEqual(robot_sim.clamp(float('nan'), 1.0), 0.0)
        self.assertEqual(robot_sim.clamp('fast', 1.0), 0.0)
        self.assertEqual(robot_sim.clamp(-9, 1.5), -1.5)

    def test_score_trace_ranges(self):
        wp = [(1.0, 0.0)]
        none = metrics.score_trace([(0, 0, 0), (60, 0, 0)], 0, 1, wp, 60)
        self.assertEqual(none['score'], 0.0)
        best = metrics.score_trace([(0, 0, 0), (2.5, 1, 0)], 1, 1, wp, 60)
        self.assertGreater(best['score'], 99.9)
        self.assertLessEqual(best['score'], 100.0)

    def test_hand_made_improvement_scores_higher(self):
        better = with_block(evolve.split_template(TEMPLATE)[1].replace('self.kp = 2.0', 'self.kp = 1.5').replace('self.kd = 0.2', 'self.kd = 0.5'))
        base = robot_sim.evaluate_file(FOLLOWER)['score']
        self.assertGreater(robot_sim.evaluate_file(write_tmp(better))['score'], base)

    def test_scorer_crash_is_score_zero(self):
        bad = write_tmp(with_block('class Controller:\n    def __init__(self, w): pass\n'
                                   '    def update(self, x, y, yaw, dt): return 1 / 0\n'))
        out = subprocess.run([sys.executable, '-B', os.path.join(LESSON, 'score.py'), bad],
                             capture_output=True, text=True, cwd=LESSON)
        result = json.loads(out.stdout)
        self.assertEqual(result['score'], 0.0)
        self.assertIn('ZeroDivisionError', result['error'])


class GuardTests(unittest.TestCase):
    def test_start_block_passes(self):
        self.assertEqual(guard.check_block(evolve.split_template(TEMPLATE)[1]), [])

    def test_rejections(self):
        cases = {
            'import os\nclass Controller:\n    def __init__(self, w): pass\n    def update(self, *a): pass\n': 'imports',
            'class Controller:\n    def __init__(self, w):\n        open("x").read()\n    def update(self, *a): pass\n': 'open',
            'class Controller:\n    def __init__(self, w): eval("1")\n    def update(self, *a): pass\n': 'eval',
            'class Controller:\n    def __init__(self, w): self.__class__\n    def update(self, *a): pass\n': '__class__',
            'class Controller(:\n': 'syntax',
            'x = 1\n': 'no class',
            'class Controller:\n    def __init__(self, w): pass\n': 'no update',
            'class Controller:\n' + '    x = 1\n' * 200: 'too long',
        }
        for code, word in cases.items():
            reasons = ' '.join(guard.check_block(code))
            self.assertIn(word, reasons, code[:40])

    def test_budget_clamps_to_hard_maximums(self):
        b = guard.Budget(1000, 1000)
        self.assertEqual(b.iterations, guard.HARD_MAX_ITERATIONS)
        self.assertEqual(b.seconds, guard.HARD_MAX_MINUTES * 60)
        self.assertTrue(b.clamped)

    def test_budget_stops(self):
        clock = FakeClock()
        b = guard.Budget(3, 1, clock=clock)
        self.assertIsNone(b.stop_reason())
        clock.t = 61
        self.assertIn('time cap', b.stop_reason())
        clock.t = 0
        b.used = 3
        self.assertIn('iteration cap', b.stop_reason())

    def test_cooler_waits_then_continues(self):
        temps = iter([85, 83, 70])
        clock = FakeClock()
        logs = []
        c = guard.Cooler(read=lambda: (next(temps), 1000, 6144), sleep=clock.sleep, log=logs.append)
        # first read inside wait_if_hot is 85, then re-reads 83, then 70 -> resumes
        c.wait_if_hot()
        self.assertEqual(clock.t, 30)
        self.assertTrue(any('85' in m for m in logs))

    def test_cooler_gives_up_if_stuck_hot(self):
        clock = FakeClock()
        c = guard.Cooler(read=lambda: (90, 1, 2), sleep=clock.sleep, log=lambda m: None)
        with self.assertRaises(guard.Cooler.Overheated):
            c.wait_if_hot()
        self.assertEqual(clock.t, guard.MAX_COOL_WAIT_S)

    def test_cooler_without_gpu_warns_once(self):
        logs = []
        c = guard.Cooler(read=lambda: None, log=logs.append)
        c.wait_if_hot()
        c.wait_if_hot()
        self.assertEqual(len(logs), 1)
        self.assertIn('80 C check is OFF', logs[0])

    def test_read_gpu_parses_nvidia_smi(self):
        class R:
            stdout = '67, 2301, 6144\n'
        import shutil
        real = shutil.which
        shutil.which = lambda name: '/usr/bin/nvidia-smi'
        try:
            self.assertEqual(guard.read_gpu(runner=lambda *a, **k: R()), (67, 2301, 6144))
        finally:
            shutil.which = real

    def test_read_gpu_none_without_nvidia_smi(self):
        import shutil
        real = shutil.which
        shutil.which = lambda name: None
        try:
            self.assertIsNone(guard.read_gpu())
        finally:
            shutil.which = real


class CappedRunTests(unittest.TestCase):
    def test_finishes_by_itself(self):
        code, reason = capped_run.run_capped([sys.executable, '-c', 'pass'], 1, read=lambda: (50, 1, 2), poll=0.05)
        self.assertEqual((code, reason), (0, None))

    def test_time_cap_stops_it(self):
        code, reason = capped_run.run_capped([sys.executable, '-c', 'import time; time.sleep(60)'], 0.01,
                                             read=lambda: None, poll=0.05, log=lambda m: None)
        self.assertEqual(code, 1)
        self.assertIn('time cap', reason)

    def test_heat_stops_it(self):
        code, reason = capped_run.run_capped([sys.executable, '-c', 'import time; time.sleep(60)'], 5,
                                             read=lambda: (81, 1, 2), poll=0.05, log=lambda m: None)
        self.assertEqual(code, 1)
        self.assertIn('81 C', reason)


class OllamaTests(unittest.TestCase):
    def test_request_shape(self):
        with FakeOllama() as srv:
            reply = OllamaClient(srv.url, 'llama3.2:3b').generate('sys', 'hi')
            path, body = srv.requests[0]
        self.assertIn('```python', reply)
        self.assertEqual(path, '/api/chat')
        self.assertEqual(body['model'], 'llama3.2:3b')
        self.assertEqual(body['keep_alive'], '60s')
        self.assertFalse(body['stream'])
        self.assertEqual(body['options']['num_ctx'], 4096)

    def test_not_running_gives_clear_error(self):
        with self.assertRaises(LLMError) as cm:
            OllamaClient('http://127.0.0.1:9', timeout=2).generate('s', 'p')
        self.assertIn('ollama serve', str(cm.exception))


class EvolveTests(unittest.TestCase):
    def run_evolve(self, llm, iterations=6, minutes=5, cooler=None, backend='plain', scorer=evolve.run_scorer):
        out = tempfile.mkdtemp()
        summary = evolve.evolve(llm, backend, 'square', guard.Budget(iterations, minutes),
                                cooler or guard.Cooler(read=lambda: None, log=lambda m: None), out,
                                pause=0, log=lambda m: None, scorer=scorer)
        return summary, out

    def test_template_roundtrip(self):
        before, block, after = evolve.split_template(TEMPLATE)
        self.assertEqual(before + block + after, TEMPLATE)

    def test_extract_code(self):
        self.assertEqual(evolve.extract_code('x\n```python\na = 1\n```\ny'), 'a = 1\n')
        self.assertIsNone(evolve.extract_code('no code here'))

    def test_mock_run_improves_and_logs_rejections(self):
        summary, out = self.run_evolve(evolve.MockLLM(0), iterations=6)
        self.assertGreater(summary['best_score'], summary['start_score'])
        self.assertEqual(summary['iterations'], 6)
        self.assertIn('iteration cap', summary['stop'])
        with open(os.path.join(out, 'evolve_log.jsonl')) as f:
            log = [json.loads(line) for line in f]
        self.assertEqual([e['status'] for e in log[:2]], ['rejected', 'rejected'])
        # the saved best file really scores what the summary says
        again = robot_sim.evaluate_file(summary['best_file'])['score']
        self.assertAlmostEqual(again, summary['best_score'], places=2)

    def test_with_fake_ollama_server(self):
        with FakeOllama() as srv:
            llm = OllamaClient(srv.url)
            summary, _ = self.run_evolve(llm, iterations=2)
            self.assertEqual(len(srv.requests), 2)
        self.assertGreater(summary['best_score'], summary['start_score'])

    def test_iteration_cap_is_exact(self):
        llm = evolve.MockLLM(0)
        self.run_evolve(llm, iterations=4)
        self.assertEqual(llm.calls, 4)

    def test_time_cap_stops_the_loop(self):
        clock = FakeClock()
        out = tempfile.mkdtemp()
        budget = guard.Budget(40, 1, clock=clock)
        summary = evolve.evolve(evolve.MockLLM(0), 'plain', 'square', budget,
                                guard.Cooler(read=lambda: None, log=lambda m: None), out,
                                pause=30, log=lambda m: None, sleep=clock.sleep)
        self.assertIn('time cap', summary['stop'])
        self.assertLessEqual(summary['iterations'], 3)  # 30 s pause per iteration, 60 s cap

    def test_overheating_stops_the_run_and_still_saves_best(self):
        clock = FakeClock()
        cooler = guard.Cooler(read=lambda: (88, 1, 2), sleep=clock.sleep, log=lambda m: None)
        summary, out = self.run_evolve(evolve.MockLLM(0), cooler=cooler)
        self.assertIn('stopped for safety', summary['stop'])
        self.assertTrue(os.path.exists(os.path.join(out, 'best_follower.py')))

    def test_model_down_stops_cleanly(self):
        summary, _ = self.run_evolve(OllamaClient('http://127.0.0.1:9', timeout=2))
        self.assertIn('model problem', summary['stop'])
        self.assertEqual(summary['best_score'], summary['start_score'])

    def test_candidate_that_hangs_scores_zero(self):
        hang = write_tmp(with_block('class Controller:\n    def __init__(self, w): pass\n'
                                    '    def update(self, x, y, yaw, dt):\n        while True:\n            pass\n'))
        result = evolve.run_scorer(hang, 'plain', 'square', timeout=3)
        self.assertEqual(result['score'], 0.0)
        self.assertIn('timeout', result['error'])

    def test_main_clamps_limits(self):
        out = tempfile.mkdtemp()
        code = evolve.main(['--llm', 'mock', '--iterations', '1', '--minutes', '999', '--pause', '0', '--out', out])
        self.assertEqual(code, 0)

    def test_evolve_never_imports_dangerous_modules_itself(self):
        # the lesson code has no eval/exec of model output: candidates only run in score.py's own process
        for name in ('evolve.py', 'ollama_client.py', 'guard.py'):
            text = open(os.path.join(LESSON, name)).read()
            self.assertNotIn('exec(', text.replace("'exec'", ''))
            self.assertNotIn('shell=True', text)


if __name__ == '__main__':
    unittest.main()

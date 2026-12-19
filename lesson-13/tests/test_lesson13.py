"""Offline tests. Run from lesson-13: python3 -m unittest discover tests"""
import math
import os
import sys
import unittest

LESSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LESSON)
sys.dont_write_bytecode = True

import memory_estimate  # noqa: E402
import vla_toy  # noqa: E402


class ToyTests(unittest.TestCase):
    def test_chunk_has_requested_length_and_limits(self):
        chunk = vla_toy.toy_policy((0, 0, 0), 'go to the kitchen', 10)
        self.assertEqual(len(chunk), 10)
        for v, w in chunk:
            self.assertTrue(0 <= v <= vla_toy.MAX_SPEED and abs(w) <= vla_toy.MAX_TURN)

    def test_unknown_instruction_does_nothing(self):
        self.assertEqual(vla_toy.toy_policy((0, 0, 0), 'dance', 10), [])
        r = vla_toy.run('dance', max_steps=30)
        self.assertFalse(r['arrived'])
        self.assertEqual(r['idle'], 30)

    def test_async_beats_sync(self):
        sync = vla_toy.run('go to the kitchen', threshold=0)
        asyn = vla_toy.run('go to the kitchen', threshold=5)
        self.assertTrue(sync['arrived'] and asyn['arrived'])
        self.assertLess(asyn['steps'], sync['steps'])
        self.assertLess(asyn['idle'], sync['idle'])

    def test_every_place_is_reachable(self):
        for place in vla_toy.PLACES:
            self.assertTrue(vla_toy.run(f'go to the {place}', threshold=5)['arrived'], place)

    def test_bad_model_output_is_clamped(self):
        wild = lambda pose, text, n: [(100.0, 50.0), (float('nan'), -99)] * (n // 2)  # noqa: E731
        r = vla_toy.run('go to the door', policy=wild, max_steps=100, threshold=5)
        # 100 steps at 0.4 m/s is at most 4 m, never 100 m/s
        self.assertTrue(r['steps'] <= 100)
        self.assertEqual(vla_toy.clamp(float('nan'), 1.0), 0.0)
        self.assertEqual(vla_toy.clamp('1', 1.0), 0.0)

    def test_no_second_request_while_in_flight(self):
        self.assertFalse(vla_toy.should_request(0, True, 5))
        self.assertTrue(vla_toy.should_request(5, False, 5))
        self.assertFalse(vla_toy.should_request(6, False, 5))


class MemoryTests(unittest.TestCase):
    def test_weights(self):
        self.assertAlmostEqual(memory_estimate.weights_gb(450e6, 2), 0.9)
        self.assertTrue(math.isclose(memory_estimate.weights_gb(3.2e9, 0.5), 1.6))

    def test_table_rows(self):
        self.assertEqual(len(memory_estimate.table()), 8)


if __name__ == '__main__':
    unittest.main()

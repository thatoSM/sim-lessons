"""Offline tests: no board, no Wokwi, no ROS. Run from lesson-14: python3 -m unittest discover tests"""
import json
import math
import os
import re
import sys
import unittest

LESSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LESSON)
sys.dont_write_bytecode = True

import mcu_protocol as P  # noqa: E402
from fake_mcu import FakeMcu  # noqa: E402
from serial_hardware import SerialHardware  # noqa: E402

sys.path.insert(0, os.path.join(LESSON, '..', 'lesson-11', 'driver'))
from diffdrive import DiffDriveOdometry  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def drive(hw, clock, left, right, seconds, period=0.1):
    for _ in range(int(round(seconds / period))):
        clock.t += period
        hw.set_wheel_speeds(left, right)


class ProtocolTests(unittest.TestCase):
    def test_encode(self):
        self.assertEqual(P.encode_wheels(0.2, -0.1), b'W 200 -100\n')

    def test_encode_clamps_and_rejects_junk(self):
        self.assertEqual(P.encode_wheels(5.0, -5.0), b'W 400 -400\n')
        for bad in (float('nan'), float('inf'), None, 'fast', True):
            self.assertEqual(P.to_mm_s(bad), 0, bad)

    def test_parse(self):
        self.assertEqual(P.parse_reply(b'OK\n'), ('OK',))
        self.assertEqual(P.parse_reply('T 12 -3'), ('T', 12, -3))
        self.assertEqual(P.parse_reply(b'D 45\r\n'), ('D', 45))
        self.assertEqual(P.parse_reply(b'E bad_args'), ('E', 'bad_args'))

    def test_parse_rejects_garbage(self):
        for bad in (b'', b'\xff\xfe', b'T 1', b'T a b', b'HELLO', b'D'):
            with self.assertRaises(P.ProtocolError, msg=bad):
                P.parse_reply(bad)


class FakeMcuTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.mcu = FakeMcu(self.clock)
        self.hw = SerialHardware(self.mcu)

    def test_ticks_match_distance(self):
        drive(self.hw, self.clock, 0.2, 0.2, 2.0)
        left, right = self.hw.read_ticks()
        metres = left / P.TICKS_PER_MM / 1000.0
        # 0.2 m/s for 2 s is 0.4 m; the first 0.1 s has no command yet, and one tick is 10 mm
        self.assertAlmostEqual(metres, 0.4, delta=0.04)
        self.assertEqual(left, right)

    def test_watchdog_stops_the_wheels(self):
        drive(self.hw, self.clock, 0.2, 0.2, 1.0)
        self.clock.t += 5.0  # the PC "crashes": no more commands
        before = self.hw.read_ticks()
        self.clock.t += 5.0
        self.assertEqual(self.hw.read_ticks(), before)
        self.assertLess(before[0] / P.TICKS_PER_MM / 1000.0, 0.2 * (1.0 + P.WATCHDOG_S + 0.1))

    def test_obstacle_blocks_forward_but_not_reverse(self):
        self.mcu.distance_cm = 10
        drive(self.hw, self.clock, 0.2, 0.2, 1.0)
        self.assertEqual(self.hw.read_ticks(), (0, 0))
        drive(self.hw, self.clock, -0.2, -0.2, 1.0)
        left, _ = self.hw.read_ticks()
        self.assertLess(left, 0)

    def test_speed_limit_is_enforced_twice(self):
        # the host clamps to max_wheel_speed, and even a raw command is clamped again by the board
        self.mcu.write(b'W 9999 9999\n')
        self.assertEqual(self.mcu.target, [P.MAX_MM_S, P.MAX_MM_S])
        drive(self.hw, self.clock, 3.0, 3.0, 1.0)
        self.assertLessEqual(self.mcu.target[0], 400)

    def test_garbage_gets_an_error_not_a_crash(self):
        self.mcu.write(b'W 1\nXYZ\n' + b'A' * 50 + b'\n')
        replies = [self.mcu.readline().strip() for _ in range(3)]
        self.assertEqual(replies, [b'E bad_args', b'E unknown', b'E too_long'])

    def test_lost_reply_keeps_old_ticks(self):
        drive(self.hw, self.clock, 0.2, 0.2, 1.0)
        good = self.hw.read_ticks()

        class Dead:
            def write(self, d):
                return len(d)

            def readline(self):
                return b''

            def close(self):
                pass

        hw = SerialHardware(Dead())
        hw.last_ticks = good
        self.assertEqual(hw.read_ticks(), good)
        self.assertGreater(hw.errors, 0)

    def test_noise_on_the_line_is_survived(self):
        self.mcu.replies.insert(0, '\x00garbage')
        self.mcu.write(b'T\n')
        self.assertIsInstance(self.hw.read_ticks(), tuple)

    def test_close_sends_stop(self):
        drive(self.hw, self.clock, 0.2, 0.2, 0.5)
        self.hw.close()
        self.assertTrue(self.mcu.closed)
        self.assertEqual(self.mcu.target, [0, 0])

    def test_distance_and_version(self):
        self.mcu.distance_cm = 77
        self.assertEqual(self.hw.distance_cm(), 77)
        self.mcu.write(b'V\n')
        self.assertEqual(P.parse_reply(self.mcu.readline()), ('V', 'robot_fw 1'))

    def test_lesson11_odometry_works_on_serial_ticks(self):
        # the unchanged Lesson 11 maths turns the board's ticks into a pose
        odo = DiffDriveOdometry(0.15)
        last = (0, 0)
        for _ in range(20):
            self.clock.t += 0.1
            self.hw.set_wheel_speeds(0.2, 0.2)
            left, right = self.hw.read_ticks()
            odo.update((left - last[0]) / P.TICKS_PER_MM / 1000.0, (right - last[1]) / P.TICKS_PER_MM / 1000.0)
            last = (left, right)
        self.assertAlmostEqual(odo.x, 0.4, delta=0.03)
        self.assertAlmostEqual(odo.y, 0.0, delta=0.01)


class SketchTests(unittest.TestCase):
    """The C++ sketch cannot run here (CI compiles it). These keep its numbers equal to the Python copy."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(LESSON, 'firmware', 'robot_fw', 'robot_fw.ino')) as f:
            cls.src = f.read()

    def number(self, name):
        return float(re.search(rf'{name}\s*=\s*([0-9.]+)', self.src).group(1))

    def test_constants_match_protocol(self):
        self.assertEqual(self.number('MAX_MM_S'), P.MAX_MM_S)
        self.assertEqual(self.number('WATCHDOG_MS'), P.WATCHDOG_S * 1000)
        self.assertEqual(self.number('STOP_CM'), P.STOP_CM)
        m = re.search(r'TICKS_PER_MM\s*=\s*([0-9.]+)\s*/\s*([0-9.]+)', self.src)
        self.assertTrue(math.isclose(float(m.group(1)) / float(m.group(2)), P.TICKS_PER_MM))

    def test_every_command_in_the_sketch_is_in_the_fake(self):
        for letter in ('W', 'T', 'D', 'S', 'V'):
            self.assertIn(f"s[0] == '{letter}'", self.src)

    def test_diagram_is_valid_json_and_pins_match(self):
        with open(os.path.join(LESSON, 'wokwi', 'diagram.json')) as f:
            d = json.load(f)
        ids = {p['id'] for p in d['parts']}
        for a, b, *_ in d['connections']:
            for end in (a, b):
                self.assertIn(end.split(':')[0], ids, end)
        pins = {c[0] for c in d['connections'] if c[0].startswith('uno:')}
        for pin, name in (('9', 'LEFT_PWM'), ('8', 'LEFT_REV'), ('10', 'RIGHT_PWM'), ('7', 'RIGHT_REV'),
                          ('3', 'TRIG'), ('2', 'ECHO')):
            self.assertIn(f'uno:{pin}', pins)
            self.assertEqual(int(re.search(rf'\b{name}\s*=\s*(\d+)', self.src).group(1)), int(pin))


if __name__ == '__main__':
    unittest.main()

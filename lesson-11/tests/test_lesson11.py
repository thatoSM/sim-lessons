"""Offline tests: no ROS, no hardware. Run from the lesson-11 folder: python3 -m unittest discover tests"""
import math
import os
import sys
import unittest

import numpy as np
import yaml

LESSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LESSON)
sys.path.insert(0, os.path.join(LESSON, 'driver'))

import diffdrive as dd  # noqa: E402
import env_dr  # noqa: E402
import physics as ph  # noqa: E402
from gymnasium.utils.env_checker import check_env  # noqa: E402
from hardware import GpioHardware, MockHardware  # noqa: E402

try:
    from gpiozero import Device
    from gpiozero.pins.mock import MockFactory, MockPWMPin
except ImportError:
    Device = None


class TestPhysics(unittest.TestCase):
    def test_strength_zero_is_the_perfect_robot(self):
        self.assertEqual(ph.sample_physics(np.random.default_rng(1), 0.0), ph.NOMINAL)

    def test_samples_stay_in_safe_ranges(self):
        rng = np.random.default_rng(0)
        for strength in (1.0, 2.0):
            for _ in range(500):
                p = ph.sample_physics(rng, strength)
                self.assertTrue(0.2 <= p.traction <= 1.0 and 0.2 <= p.turn_scrub <= 1.0)
                self.assertGreater(p.mass_scale, 0.0)
                self.assertTrue(p.gain_left >= 0.2 and p.gain_right >= 0.2)
                self.assertTrue(0 <= p.latency_steps <= 12)
                self.assertTrue(p.pos_noise >= 0 and p.yaw_noise >= 0)

    def test_same_seed_same_robot(self):
        a = ph.sample_physics(np.random.default_rng(5), 1.0)
        b = ph.sample_physics(np.random.default_rng(5), 1.0)
        self.assertEqual(a, b)

    def test_robots_differ(self):
        rng = np.random.default_rng(5)
        self.assertNotEqual(ph.sample_physics(rng, 1.0), ph.sample_physics(rng, 1.0))

    def test_equal_wheels_drive_straight_and_unequal_wheels_curve(self):
        left, right = ph.wheel_targets(0.3, 0.0, ph.NOMINAL)
        v, w = ph.body_speed(left, right, ph.NOMINAL)
        self.assertAlmostEqual(v, 0.3)
        self.assertAlmostEqual(w, 0.0)
        weak_left = ph.Physics(gain_left=0.8)
        v, w = ph.body_speed(*ph.wheel_targets(0.3, 0.0, weak_left), weak_left)
        self.assertGreater(w, 0.0)  # the right wheel is faster, so the robot drifts to the LEFT (positive turn)


class TestEnv(unittest.TestCase):
    def test_gymnasium_api_perfect_and_randomised(self):
        check_env(env_dr.RealisticGoToEnv())
        check_env(env_dr.RealisticGoToEnv(randomise=True))

    def drive_straight_at_goal(self, physics, steps=40):
        env = env_dr.RealisticGoToEnv(physics=physics)
        env.reset(seed=0)
        env.yaw = math.atan2(env.goal[1] - env.y, env.goal[0] - env.x)  # face the goal
        start = (env.x, env.y)
        for _ in range(steps):
            env.step(np.array([1.0, 0.0]))
        return math.hypot(env.x - start[0], env.y - start[1])

    def test_perfect_robot_moves_at_full_speed(self):
        self.assertAlmostEqual(self.drive_straight_at_goal(ph.NOMINAL), 40 * env_dr.DT * 0.4, places=2)

    def test_latency_delays_motion(self):
        slow_start = self.drive_straight_at_goal(ph.Physics(latency_steps=10))
        self.assertLess(slow_start, self.drive_straight_at_goal(ph.NOMINAL) - 0.1)

    def test_slip_and_weak_motors_slow_the_robot(self):
        self.assertLess(self.drive_straight_at_goal(ph.Physics(traction=0.6)), self.drive_straight_at_goal(ph.NOMINAL))
        self.assertLess(self.drive_straight_at_goal(ph.Physics(gain_left=0.5, gain_right=0.5)),
                        self.drive_straight_at_goal(ph.NOMINAL))

    def test_noise_changes_only_what_the_policy_sees(self):
        env = env_dr.RealisticGoToEnv(physics=ph.Physics(pos_noise=0.05, yaw_noise=0.1))
        env.reset(seed=1)
        a, b = env._observation(), env._observation()
        self.assertFalse(np.array_equal(a, b))  # two looks, two different readings of the same true pose

    def test_spawn_is_not_always_the_origin(self):
        env = env_dr.RealisticGoToEnv()
        starts = {(round(env.reset(seed=s) and env.x, 2), round(env.y, 2)) for s in range(10)}
        self.assertGreater(len(starts), 5)

    def test_randomised_env_changes_robot_every_episode(self):
        env = env_dr.RealisticGoToEnv(randomise=True)
        robots = set()
        for s in range(10):
            env.reset(seed=s)
            robots.add(env.physics)
        self.assertGreater(len(robots), 5)


class TestSimRobot(unittest.TestCase):
    def test_matches_the_training_environment(self):
        # Same robot, same commands: SimRobot and RealisticGoToEnv must agree, or the comparison is unfair
        physics = ph.Physics(traction=0.8, turn_scrub=0.7, mass_scale=1.5, gain_left=0.8, gain_right=1.1, latency_steps=3)
        env = env_dr.RealisticGoToEnv(physics=physics)
        env.reset(seed=3)
        sim = ph.SimRobot(physics, env.x, env.y, env.yaw)
        rng = np.random.default_rng(0)
        for _ in range(60):
            action = rng.uniform(-1, 1, size=2)
            env.step(action)
            v, w = env_dr.scale_action(action)
            sim.step(v, w, env_dr.DT)
        self.assertAlmostEqual(sim.x, env.x, places=6)
        self.assertAlmostEqual(sim.y, env.y, places=6)
        self.assertAlmostEqual(sim.yaw, env.yaw, places=6)


class TestDriveMaths(unittest.TestCase):
    def test_twist_to_wheels_and_back(self):
        left, right = dd.twist_to_wheels(0.2, 1.0, 0.15)
        self.assertAlmostEqual((left + right) / 2, 0.2)
        self.assertAlmostEqual((right - left) / 0.15, 1.0)

    def test_odometry_straight_line(self):
        odo = dd.DiffDriveOdometry(0.15)
        for _ in range(10):
            odo.update(0.1, 0.1)
        self.assertAlmostEqual(odo.x, 1.0)
        self.assertAlmostEqual(odo.y, 0.0)
        self.assertAlmostEqual(odo.yaw, 0.0)

    def test_odometry_turn_on_the_spot(self):
        odo = dd.DiffDriveOdometry(0.15)
        for _ in range(100):  # a quarter turn: arc of each wheel = (pi/2) * 0.075
            odo.update(-0.075 * (math.pi / 2) / 100, 0.075 * (math.pi / 2) / 100)
        self.assertAlmostEqual(odo.yaw, math.pi / 2, places=3)
        self.assertAlmostEqual(odo.x, 0.0, places=3)

    def test_odometry_yaw_wraps(self):
        odo = dd.DiffDriveOdometry(0.15)
        odo.yaw = math.pi - 0.01
        odo.update(-0.01, 0.01)
        self.assertLess(odo.yaw, 0.0)  # went past +pi and came out at -pi

    def test_safe_command_clamps_and_rejects_nan(self):
        self.assertEqual(dd.safe_command(5.0, -9.0, 0.3, 1.5), (0.3, -1.5))
        self.assertEqual(dd.safe_command(float('nan'), 1.0, 0.3, 1.5), (0.0, 0.0))
        self.assertEqual(dd.safe_command(0.1, float('inf'), 0.3, 1.5), (0.0, 0.0))

    def test_watchdog(self):
        dog = dd.CmdWatchdog(0.5)
        self.assertTrue(dog.expired(0.0))  # nothing received yet: stay stopped
        dog.feed(10.0)
        self.assertFalse(dog.expired(10.4))
        self.assertTrue(dog.expired(10.6))
        dog.feed(10.6)
        self.assertFalse(dog.expired(11.0))


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestMockHardware(unittest.TestCase):
    RADIUS, TPR = 0.0325, 20
    PER_TICK = 2 * math.pi * RADIUS / TPR  # about 1 cm per tick

    def run_for(self, hw, clock, seconds, speed):
        hw.read_ticks()
        hw.set_wheel_speeds(speed, speed)
        for _ in range(int(seconds * 50)):
            clock.t += 0.02
            ticks = hw.read_ticks()
        return ticks

    def test_ticks_match_distance(self):
        clock = FakeClock()
        hw = MockHardware(self.RADIUS, self.TPR, clock=clock)
        left, right = self.run_for(hw, clock, 2.0, 0.2)
        self.assertAlmostEqual(left * self.PER_TICK, 0.4, delta=0.03)  # 0.2 m/s for 2 s, whole ticks only
        self.assertEqual(left, right)

    def test_weak_motor_rolls_less(self):
        clock = FakeClock()
        hw = MockHardware(self.RADIUS, self.TPR, ph.Physics(gain_left=0.6), clock=clock)
        left, right = self.run_for(hw, clock, 2.0, 0.2)
        self.assertLess(left, right * 0.7)

    def test_latency_delays_the_start(self):
        clock = FakeClock()
        hw = MockHardware(self.RADIUS, self.TPR, ph.Physics(latency_steps=25), clock=clock)  # 25 * 0.02 = 0.5 s
        left, _ = self.run_for(hw, clock, 0.4, 0.2)
        self.assertEqual(left, 0)

    def test_stop_stops(self):
        clock = FakeClock()
        hw = MockHardware(self.RADIUS, self.TPR, clock=clock)
        self.run_for(hw, clock, 1.0, 0.2)
        hw.stop()
        before = hw.read_ticks()
        clock.t += 1.0
        self.assertEqual(hw.read_ticks(), before)


@unittest.skipIf(Device is None, 'gpiozero is not installed')
class TestGpioHardware(unittest.TestCase):
    PINS = {'left_in1': 17, 'left_in2': 27, 'left_en': 12, 'right_in1': 22, 'right_in2': 23, 'right_en': 13,
            'left_encoder': 5, 'right_encoder': 6}

    def setUp(self):
        self.old = Device.pin_factory
        Device.pin_factory = MockFactory(pin_class=MockPWMPin)  # pretend pins: no Raspberry Pi needed
        self.hw = GpioHardware(self.PINS, max_wheel_speed=0.45, wheel_radius=0.0325, ticks_per_rev=20)

    def tearDown(self):
        self.hw.close()
        Device.pin_factory = self.old

    def test_duty_cycle_mapping(self):
        self.assertEqual(self.hw._duty(0.0), 0.0)
        self.assertAlmostEqual(self.hw._duty(0.45), 1.0)
        self.assertAlmostEqual(self.hw._duty(-0.45), -1.0)
        self.assertGreaterEqual(self.hw._duty(0.001), self.hw.min_duty)  # a small command still moves the motor
        self.assertEqual(self.hw._duty(10.0), 1.0)                       # never more than full power

    def test_motors_get_the_values(self):
        self.hw.set_wheel_speeds(0.45, -0.45)
        self.assertAlmostEqual(self.hw.motors[0].value, 1.0)
        self.assertAlmostEqual(self.hw.motors[1].value, -1.0)
        self.hw.stop()
        self.assertEqual((self.hw.motors[0].value, self.hw.motors[1].value), (0, 0))

    def test_encoder_ticks_follow_the_direction_of_the_command(self):
        pin = Device.pin_factory.pin(5)
        self.hw.set_wheel_speeds(0.2, 0.2)
        for _ in range(3):
            pin.drive_low()
            pin.drive_high()
        self.hw.set_wheel_speeds(-0.2, -0.2)
        for _ in range(2):
            pin.drive_low()
            pin.drive_high()
        self.assertEqual(self.hw.read_ticks(), (1, 0))  # 3 forward, 2 backward

    def test_pin_file_is_valid(self):
        with open(os.path.join(LESSON, 'driver', 'pins_pi.yaml')) as f:
            pins = yaml.safe_load(f)
        self.assertEqual(set(pins), set(self.PINS))
        self.assertEqual(len(set(pins.values())), len(pins))          # no pin used twice
        self.assertTrue(all(2 <= p <= 27 for p in pins.values()))     # valid BCM numbers on the 40-pin header
        self.assertTrue(pins['left_en'] in (12, 13, 18, 19) and pins['right_en'] in (12, 13, 18, 19))  # PWM pins


if __name__ == '__main__':
    unittest.main()

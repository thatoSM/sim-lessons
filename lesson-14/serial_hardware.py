"""Lesson 14: SerialHardware, the third kind of Lesson 11 `Hardware`: motors behind a microcontroller.

The Lesson 11 driver node talks to a Hardware object (set_wheel_speeds, read_ticks, stop, close). Here those
four calls become lines of text over a USB serial cable to the board running firmware/robot_fw.

`transport` is anything with write(bytes), readline() -> bytes and close(): a pyserial `Serial`, or
`FakeMcu` in tests. So nothing in this file needs a board.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lesson-11', 'driver'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lesson-11'))

from hardware import Hardware  # noqa: E402
from mcu_protocol import ProtocolError, encode_wheels, parse_reply  # noqa: E402


class SerialHardware(Hardware):
    def __init__(self, transport, max_wheel_speed=0.4):
        self.port = transport
        self.max_wheel_speed = max_wheel_speed
        self.last_ticks = (0, 0)
        self.errors = 0

    def _ask(self, command, expect):
        """Send one line, read replies until one of kind `expect` arrives. Returns it, or None on trouble."""
        self.port.write(command)
        for _ in range(4):  # an 'OK' for an earlier command may still be waiting; skip a few lines
            raw = self.port.readline()
            if not raw:
                break
            try:
                reply = parse_reply(raw)
            except ProtocolError:
                self.errors += 1
                continue
            if reply[0] == expect:
                return reply
            if reply[0] == 'E':
                self.errors += 1
        self.errors += 1
        return None

    def set_wheel_speeds(self, left, right):
        limit = self.max_wheel_speed
        left, right = max(-limit, min(limit, left)), max(-limit, min(limit, right))
        self._ask(encode_wheels(left, right), 'OK')

    def read_ticks(self):
        reply = self._ask(b'T\n', 'T')
        if reply is not None:
            self.last_ticks = (reply[1], reply[2])
        return self.last_ticks  # on a lost reply: the old numbers, so odometry just pauses

    def distance_cm(self):
        reply = self._ask(b'D\n', 'D')
        return None if reply is None else reply[1]

    def close(self):
        self.port.write(b'S\n')
        self.port.close()


def open_port(device, baud=115200):
    """A real USB serial port. pyserial is only needed here (pip install pyserial); Windows: 'COM3'."""
    import serial  # imported late so the rest of the lesson works without pyserial
    return serial.Serial(device, baud, timeout=0.2)

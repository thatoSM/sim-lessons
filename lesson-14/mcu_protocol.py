"""The line protocol between the PC (ROS 2 driver) and the microcontroller. Plain text, one command per line.

  host -> board:  W <left> <right>   wheel speeds in mm/s, whole numbers
                  T                  ask for the tick counters
                  D                  ask for the distance ahead in cm
                  S                  stop now
                  V                  version
  board -> host:  OK | T <left> <right> | D <cm> | V robot_fw 1 | E <reason>

The same rules are written in C++ in firmware/robot_fw/robot_fw.ino. Keep the two in step.
"""
import math

MAX_MM_S = 400
WATCHDOG_S = 0.5
STOP_CM = 15
TICKS_PER_MM = 20.0 / 207.0  # 20 ticks per turn of a 33 mm radius wheel
MAX_LINE = 31


class ProtocolError(ValueError):
    pass


def to_mm_s(metres_per_second):
    """m/s -> whole mm/s, limited to +-400. NaN, infinity and non-numbers become 0 (stop)."""
    if isinstance(metres_per_second, bool) or not isinstance(metres_per_second, (int, float)):
        return 0
    if not math.isfinite(metres_per_second):
        return 0
    return max(-MAX_MM_S, min(MAX_MM_S, int(round(metres_per_second * 1000.0))))


def encode_wheels(left_m_s, right_m_s):
    return f'W {to_mm_s(left_m_s)} {to_mm_s(right_m_s)}\n'.encode('ascii')


def parse_reply(line):
    """Turn one reply line (bytes or str) into ('OK',), ('T', l, r), ('D', cm), ('V', text) or raise ProtocolError."""
    if isinstance(line, bytes):
        try:
            line = line.decode('ascii')
        except UnicodeDecodeError as e:
            raise ProtocolError('not ASCII (wrong baud rate?)') from e
    parts = line.strip().split()
    if not parts:
        raise ProtocolError('empty reply')
    kind = parts[0]
    try:
        if kind == 'OK' and len(parts) == 1:
            return ('OK',)
        if kind == 'T' and len(parts) == 3:
            return ('T', int(parts[1]), int(parts[2]))
        if kind == 'D' and len(parts) == 2:
            return ('D', int(parts[1]))
        if kind == 'V':
            return ('V', ' '.join(parts[1:]))
        if kind == 'E':
            return ('E', ' '.join(parts[1:]))
    except ValueError as e:
        raise ProtocolError(f'bad number in {line!r}') from e
    raise ProtocolError(f'unknown reply {line!r}')

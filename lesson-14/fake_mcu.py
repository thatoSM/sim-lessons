"""A Python copy of the firmware's rules, shaped like a serial port (write / readline), for tests and CI.

It is NOT the sketch: CI compiles the sketch separately. This copy exists so the ROS 2 side can be tested
with no board, no Wokwi and no internet. Same limits, same watchdog, same obstacle reflex.
"""
import mcu_protocol as P


class FakeMcu:
    def __init__(self, clock, distance_cm=400):
        self.clock = clock
        self.distance_cm = distance_cm  # change it in a test to put a wall in front of the robot
        self.target = [0, 0]
        self.ticks = [0.0, 0.0]
        self.last_cmd = clock()
        self.last_step = clock()
        self.replies = []
        self.buffer = b''
        self.closed = False

    # ---- the serial-port-shaped part -----------------------------------------------------------
    def write(self, data):
        self._advance()
        self.buffer += data
        while b'\n' in self.buffer or b'\r' in self.buffer:
            for sep in (b'\n', b'\r'):
                if sep in self.buffer:
                    line, self.buffer = self.buffer.split(sep, 1)
                    break
            if line.strip():
                self.replies.append(self._handle(line.decode('ascii', 'replace').strip()))
        return len(data)

    def readline(self):
        self._advance()
        return (self.replies.pop(0) + '\n').encode() if self.replies else b''

    def reset_input_buffer(self):
        self.replies.clear()

    def close(self):
        self.closed = True

    # ---- the firmware's rules ------------------------------------------------------------------
    def _advance(self):
        now = self.clock()
        while now - self.last_step >= 0.02 - 1e-12:  # 20 ms steps, like the sketch
            self.last_step += 0.02
            t = self.last_step
            if t - self.last_cmd > P.WATCHDOG_S and any(self.target):
                self.target = [0, 0]
            if self.distance_cm < P.STOP_CM and (self.target[0] > 0 or self.target[1] > 0):
                self.target = [0, 0]
            for i in (0, 1):
                self.ticks[i] += self.target[i] * 0.02 * P.TICKS_PER_MM

    def _handle(self, s):
        if len(s) > P.MAX_LINE:
            return 'E too_long'
        if s[0] == 'W':
            try:
                _, left, right = s.split()
                left, right = int(left), int(right)
            except ValueError:
                return 'E bad_args'
            self.target = [max(-P.MAX_MM_S, min(P.MAX_MM_S, left)), max(-P.MAX_MM_S, min(P.MAX_MM_S, right))]
            self.last_cmd = self.clock()
            return 'OK'
        if s[0] == 'T':
            return f'T {int(self.ticks[0])} {int(self.ticks[1])}'
        if s[0] == 'D':
            return f'D {self.distance_cm}'
        if s[0] == 'S':
            self.target = [0, 0]
            return 'OK'
        if s[0] == 'V':
            return 'V robot_fw 1'
        return 'E unknown'

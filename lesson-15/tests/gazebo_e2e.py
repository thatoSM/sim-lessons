"""The real thing, headless: talks to commander.py over its socket and watches the robot's odometry.

Needs sim.launch.py and `commander.py --solution --no-ai --listen` running. Used by CI.
"""
import math
import socket
import sys
import threading
import time

import rclpy
from nav_msgs.msg import Odometry

LINES = []


def connect():
    end = time.monotonic() + 240
    while True:
        try:
            s = socket.create_connection(('127.0.0.1', 8765), timeout=5)
            s.settimeout(None)
            return s
        except OSError:
            assert time.monotonic() < end, 'commander.py never opened its port'
            time.sleep(2)


def main():
    rclpy.init()
    node = rclpy.create_node('e2e_watcher')
    odom = []
    node.create_subscription(Odometry, 'odom', lambda m: odom.append(m), 10)

    def spin(seconds, until=None):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.05)
            if until and until():
                return True
        return False

    def speed():
        t = odom[-1].twist.twist
        return abs(t.linear.x), abs(t.angular.z)

    def position():
        p = odom[-1].pose.pose.position
        return p.x, p.y

    def yaw():
        q = odom[-1].pose.pose.orientation
        return 2 * math.atan2(q.z, q.w)

    s = connect()

    def read():
        for line in s.makefile('r', encoding='utf-8'):
            print('robot:', line.strip(), flush=True)
            LINES.append(line.strip())

    def send(text):
        print('>', text, flush=True)
        s.sendall((text + '\n').encode())

    def heard(part, since):
        return lambda: any(part in line for line in LINES[since:])

    threading.Thread(target=read, daemon=True).start()
    send('voice-robot 1')
    assert spin(30, lambda: odom), 'no /odom: is Gazebo running?'

    print('== turn left ninety degrees')
    before = yaw()
    send('turn left ninety degrees')
    spin(3)
    assert spin(60, lambda: speed()[1] < 0.02), 'the turn never ended'
    turned = math.degrees(math.atan2(math.sin(yaw() - before), math.cos(yaw() - before)))
    print(f'turned {turned:.0f} degrees')
    assert 75 < turned < 105

    print('== stop while driving')
    send('go to the kitchen')
    start = position()
    assert spin(90, lambda: math.dist(position(), start) > 0.5), 'the robot did not start driving'
    said_stop = time.monotonic()
    send('stop')
    assert spin(10, lambda: speed()[0] < 0.02 and speed()[1] < 0.05), 'the robot did not stop'
    print(f'stopped {time.monotonic() - said_stop:.2f} s after "stop"')
    assert time.monotonic() - said_stop < 2.0
    where = position()
    spin(8)
    moved = math.dist(position(), where)
    print(f'moved {moved:.2f} m in the 8 s after stopping')
    assert moved < 0.15

    print('== a bad command moves nothing')
    mark = len(LINES)
    send('go to mars')
    assert spin(20, heard('do not understand', mark))

    print('== continue, and arrive')
    mark = len(LINES)
    send('continue')
    assert spin(240, heard('Arrived at kitchen', mark)), 'never arrived'

    s.close()
    node.destroy_node()
    rclpy.try_shutdown()
    print('GAZEBO END TO END: PASS')


if __name__ == '__main__':
    sys.exit(main())

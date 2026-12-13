"""Try the controller WITHOUT Gazebo: a tiny pretend robot. Run: python3 sim_test.py

Prints where the robot is once a second. Change the gains below and run it again:
a quick way to see what P, I and D do before using the slow real simulator.
"""
import math

from controller import WaypointController

KP, KI, KD = 2.0, 0.0, 0.2


def simulate(controller, seconds=60.0, dt=0.05, verbose=True):
    x = y = yaw = 0.0
    t = 0.0
    while t < seconds and not controller.done:
        v, w, reached = controller.update(x, y, yaw, dt)
        # The simplest robot model: move forward v, turn w (what DiffDrive does, minus the physics)
        x += v * math.cos(yaw) * dt
        y += v * math.sin(yaw) * dt
        yaw += w * dt
        t += dt
        if reached and verbose:
            print(f't={t:5.1f}s reached waypoint {controller.index} at x={x:.2f} y={y:.2f}')
    return x, y, t


if __name__ == '__main__':
    square = [(2.0, 0.0), (2.0, 2.0), (0.0, 2.0), (0.0, 0.0)]
    ctl = WaypointController(square, kp=KP, ki=KI, kd=KD)
    x, y, t = simulate(ctl)
    print(f'finished: x={x:.2f} y={y:.2f} after {t:.1f}s, done={ctl.done}')

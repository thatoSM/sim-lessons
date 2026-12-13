"""Lesson 6: a pretend robot AND lidar (no Gazebo), built from the same map.

It does what Gazebo + the bridge do for us: listens to /cmd_vel, publishes /odom, the odom -> base_footprint
transform, and /scan. Handy if Gazebo is slow, and CI uses it to test the whole Nav2 setup.
"""
import math
import os

import rclpy
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from tf2_ros import TransformBroadcaster

HERE = os.path.dirname(os.path.abspath(__file__))
START = (-3.0, -2.0, 0.0)  # same as START_X, START_Y, START_YAW in nav_params.py
DT = 0.02
BEAMS = 180
RANGE_MIN, RANGE_MAX = 0.12, 8.0


def read_map(directory):
    """Read map.yaml + map.pgm (the simple binary 'P5' format) into plain Python values."""
    info = {}
    with open(os.path.join(directory, 'map.yaml')) as f:
        for line in f:
            if ':' in line and not line.startswith('#'):
                key, value = line.split(':', 1)
                info[key.strip()] = value.split('#')[0].strip()
    origin = [float(v) for v in info['origin'].strip('[]').split(',')]
    with open(os.path.join(directory, info['image']), 'rb') as f:
        data = f.read()
    # Header is 3 lines: P5, "width height", maxval
    magic, size, _maxval, pixels = data.split(b'\n', 3)
    assert magic == b'P5'
    width, height = (int(v) for v in size.split())
    return {'width': width, 'height': height, 'res': float(info['resolution']),
            'ox': origin[0], 'oy': origin[1], 'pixels': pixels}


def occupied(m, x, y):
    col = int((x - m['ox']) / m['res'])
    row = m['height'] - 1 - int((y - m['oy']) / m['res'])
    if not (0 <= col < m['width'] and 0 <= row < m['height']):
        return True  # outside the map counts as a wall
    return m['pixels'][row * m['width'] + col] < 128


def cast_ray(m, x, y, angle, step=0.04):
    dx, dy = math.cos(angle), math.sin(angle)
    r = RANGE_MIN
    while r < RANGE_MAX:
        if occupied(m, x + dx * r, y + dy * r):
            return r
        r += step
    return float('inf')


class FakeWorld(Node):
    def __init__(self):
        super().__init__('fake_world')
        self.map = read_map(os.path.join(HERE, 'map'))
        self.wx, self.wy, self.wyaw = START   # true pose in the map
        self.ox = self.oy = self.oyaw = 0.0   # odometry pose: starts at 0, like Gazebo's DiffDrive
        self.v = self.w = 0.0
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
        self.odom_pub = self.create_publisher(Odometry, 'odom', 10)
        self.scan_pub = self.create_publisher(LaserScan, 'scan', 10)
        self.tf = TransformBroadcaster(self)
        self.create_timer(DT, self.on_timer)
        self.create_timer(0.1, self.on_scan)

    def on_cmd(self, msg):
        self.v, self.w = msg.linear.x, msg.angular.z

    def on_timer(self):
        self.wx += self.v * math.cos(self.wyaw) * DT
        self.wy += self.v * math.sin(self.wyaw) * DT
        self.wyaw += self.w * DT
        self.ox += self.v * math.cos(self.oyaw) * DT
        self.oy += self.v * math.sin(self.oyaw) * DT
        self.oyaw += self.w * DT
        stamp = self.get_clock().now().to_msg()
        qz, qw = math.sin(self.oyaw / 2.0), math.cos(self.oyaw / 2.0)

        odom = Odometry()
        odom.header.stamp = stamp
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_footprint'
        odom.pose.pose.position.x = self.ox
        odom.pose.pose.position.y = self.oy
        odom.pose.pose.orientation.z = qz
        odom.pose.pose.orientation.w = qw
        odom.twist.twist.linear.x = self.v
        odom.twist.twist.angular.z = self.w
        self.odom_pub.publish(odom)

        t = TransformStamped()
        t.header.stamp = stamp
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_footprint'
        t.transform.translation.x = self.ox
        t.transform.translation.y = self.oy
        t.transform.rotation.z = qz
        t.transform.rotation.w = qw
        self.tf.sendTransform(t)

    def on_scan(self):
        # The lidar sits 0.1 m in front of the robot's centre (see lidar_joint in robot.urdf)
        lx = self.wx + 0.1 * math.cos(self.wyaw)
        ly = self.wy + 0.1 * math.sin(self.wyaw)
        scan = LaserScan()
        scan.header.stamp = self.get_clock().now().to_msg()
        scan.header.frame_id = 'lidar_link'
        scan.angle_min = -math.pi
        scan.angle_max = math.pi
        scan.angle_increment = 2 * math.pi / BEAMS
        scan.range_min = RANGE_MIN
        scan.range_max = RANGE_MAX
        scan.scan_time = 0.1
        scan.ranges = [cast_ray(self.map, lx, ly, self.wyaw + scan.angle_min + i * scan.angle_increment)
                       for i in range(BEAMS)]
        self.scan_pub.publish(scan)


def main():
    rclpy.init()
    node = FakeWorld()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()

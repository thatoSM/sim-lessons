"""Lesson 14 exercise solution."""

STOP_CM = 15
SLOW_CM = 40


def limit_speed(distance_cm, speed_mm_s):
    if speed_mm_s <= 0:
        return speed_mm_s  # WHY: reversing away from a wall must never be blocked
    if distance_cm <= STOP_CM:
        return 0
    if distance_cm >= SLOW_CM:
        return speed_mm_s
    return speed_mm_s * (distance_cm - STOP_CM) / (SLOW_CM - STOP_CM)

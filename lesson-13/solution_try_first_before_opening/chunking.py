"""Lesson 13 exercise solution."""


def should_request(queue_len, in_flight, threshold):
    # WHY not in_flight: two requests at once would queue two overlapping chunks and the robot would jerk
    return (not in_flight) and queue_len <= threshold

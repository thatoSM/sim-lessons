"""Lesson 13 exercise: decide when to ask the model for the next action chunk.

Fill in the TODO, then run `python3 check_exercise.py` from the lesson-13 folder.
"""


def should_request(queue_len, in_flight, threshold):
    """Return True if we should start a new model request now.

    queue_len: how many actions are still waiting to be driven
    in_flight: True if a request has already been sent and its answer has not arrived yet
    threshold: ask when the queue is this short or shorter (0 = only when it is empty)
    """
    # TODO: ask only when NO request is in flight AND the queue has at most `threshold` actions left.
    return False

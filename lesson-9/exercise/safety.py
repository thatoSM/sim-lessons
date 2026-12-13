"""Lesson 9 exercise: decide whether something is in the robot's way.

`detections` is a list of Detection objects from detector.py (fields: x1, y1, x2, y2, score, label).
Check with:  python3 check_exercise.py
"""


def object_ahead(detections, image_width, labels=('person',), min_score=0.5):
    """Return True if a wanted object is in the MIDDLE THIRD of the picture (straight ahead)."""
    # TODO 1: loop over the detections and skip the ones that are not in `labels` or score below min_score.
    # TODO 2: the middle of a box is (x1 + x2) / 2. It is "ahead" if it lies between
    #         image_width / 3 and 2 * image_width / 3.
    # TODO 3: return True as soon as one detection is ahead; False if none is.
    return False

"""Lesson 9 exercise solution."""


def object_ahead(detections, image_width, labels=('person',), min_score=0.5):
    for d in detections:
        if d.label not in labels or d.score < min_score:
            continue
        centre = (d.x1 + d.x2) / 2.0
        if image_width / 3.0 <= centre <= 2.0 * image_width / 3.0:
            return True
    return False

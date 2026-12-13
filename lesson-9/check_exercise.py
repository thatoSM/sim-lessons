"""Check your exercise WITHOUT ROS. Run from the lesson-9 folder: python3 check_exercise.py
Pass a different file to check another version: python3 check_exercise.py some_file.py
"""
import importlib.util
import sys

from detector import Detection


def load(path):
    spec = importlib.util.spec_from_file_location('safety', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def det(label, cx, score=0.9):
    return Detection(cx - 20, 100, cx + 20, 300, score, 0, label)


CASES = [
    ('a person in the middle', [det('person', 320)], True),
    ('a person at the far left', [det('person', 40)], False),
    ('a person at the far right', [det('person', 600)], False),
    ('a car in the middle (not a wanted label)', [det('car', 320)], False),
    ('a person with a low score', [det('person', 320, score=0.3)], False),
    ('two objects, only the second one counts', [det('car', 320), det('person', 300)], True),
    ('nothing detected', [], False),
]

if __name__ == '__main__':
    file = sys.argv[1] if len(sys.argv) > 1 else 'exercise/safety.py'
    fn = load(file).object_ahead
    failed = 0
    for name, dets, expected in CASES:
        got = fn(dets, 640)
        print(f"{'ok  ' if got == expected else 'FAIL'} {name}: got {got}, expected {expected}")
        failed += got != expected
    print('PASS' if not failed else f'NOT YET: {failed} of {len(CASES)} cases wrong')
    sys.exit(1 if failed else 0)

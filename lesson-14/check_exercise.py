"""Check your obstacle reflex. Run from the lesson-14 folder: python3 check_exercise.py [other_file.py]"""
import importlib.util
import sys


def load(path):
    spec = importlib.util.spec_from_file_location('reflex_file', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(path):
    f = load(path).limit_speed
    cases = [
        ((200, 300), 300, 'far away: unchanged'),
        ((40, 300), 300, 'exactly 40 cm: unchanged'),
        ((15, 300), 0, 'exactly 15 cm: stop'),
        ((5, 300), 0, 'closer than 15 cm: stop'),
        ((27.5, 300), 150, 'halfway between 15 and 40 cm: half speed'),
        ((5, -300), -300, 'reversing is always allowed, even right next to the wall'),
        ((5, 0), 0, 'standing still stays still'),
    ]
    bad = 0
    for args, want, text in cases:
        got = f(*args)
        ok = abs(got - want) < 1e-6
        bad += not ok
        print(('ok     ' if ok else 'NOT YET'), f'limit_speed{args} = {got}  ({text})')
    print('PASS' if not bad else f'{bad} check(s) failed')
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'exercise/reflex.py'))

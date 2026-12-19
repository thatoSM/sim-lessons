"""Check your fitness function. Run from the lesson-12 folder: python3 check_exercise.py

Pass a different file to check another version: python3 check_exercise.py some_file.py
"""
import importlib.util
import sys


def load(path):
    spec = importlib.util.spec_from_file_location('fitness_file', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(path):
    f = load(path).fitness
    problems = []

    def check(ok, text):
        if not ok:
            problems.append(text)

    perfect = f(4, 4, 20.0, 20.0, 0)
    check(abs(perfect - 100.0) < 1e-6, f'a perfect run should score 100, got {perfect}')
    check(f(4, 4, 20.0, 20.0, 0) > f(4, 4, 40.0, 20.0, 0), 'a faster run should score higher')
    check(f(4, 4, 25.0, 20.0, 0) > f(4, 4, 25.0, 20.0, 6), 'a calmer run should score higher')
    check(f(4, 4, 80.0, 20.0, 30) > f(3, 4, 20.0, 20.0, 0),
          'reaching ALL waypoints (even slowly and wobbly) must beat skipping one (the cheat)')
    check(f(0, 4, 5.0, 20.0, 0) == 0.0, 'reaching nothing must score 0 (no speed points for a run that went nowhere)')
    check(f(2, 4, 3.0, 20.0, 0) <= 50.0, 'half the waypoints can never earn more than 25 points')
    for args in [(4, 4, 1.0, 20.0, 0), (4, 4, 500.0, 20.0, 99), (1, 4, 10.0, 20.0, 3)]:
        v = f(*args)
        check(0.0 <= v <= 100.0, f'score must stay between 0 and 100, got {v} for {args}')
    return perfect, problems


if __name__ == '__main__':
    file = sys.argv[1] if len(sys.argv) > 1 else 'exercise/fitness.py'
    perfect, problems = run(file)
    print(f'perfect run scores {perfect}')
    for p in problems:
        print('NOT YET:', p)
    print('PASS' if not problems else f'{len(problems)} check(s) failed')
    sys.exit(0 if not problems else 1)

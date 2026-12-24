"""Check your two exercises without ROS.  Run in the lesson-15 folder:  python3 check_exercise.py
To check the solutions instead:  python3 check_exercise.py solution_try_first_before_opening
"""
import sys

import safety

if __name__ == '__main__':
    folder = sys.argv[1] if len(sys.argv) > 1 else safety.EXERCISE
    failed = False
    for title, problems in (
            ('Exercise 1, plan checker', safety.checker_problems(safety.load(folder, 'checker'))),
            ('Exercise 2, stop rule', safety.stop_problems(safety.load(folder, 'stop_rule')))):
        print(f'{title}: {"PASS" if not problems else f"NOT YET, {len(problems)} problems"}')
        for p in problems[:5]:
            print(f'  - {p}')
        failed = failed or bool(problems)
    sys.exit(1 if failed else 0)

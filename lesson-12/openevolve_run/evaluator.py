"""OpenEvolve calls evaluate(program_path) for every candidate and keeps the dictionary it returns.

'combined_score' is the number OpenEvolve tries to raise. We reuse score.py, so the number is the same
as the one evolve.py uses. Unsafe code is rejected here too, with the same checks as evolve.py.
"""
import json
import os
import re
import subprocess
import sys

LESSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LESSON)

import guard  # noqa: E402


def evaluate(program_path):
    text = open(program_path).read()
    m = re.search(r'# EVOLVE-BLOCK-START\n(.*?)# EVOLVE-BLOCK-END', text, re.S)
    problems = guard.check_block(m.group(1)) if m else ['EVOLVE-BLOCK markers are missing']
    if problems:
        return {'combined_score': 0.0, 'error': '; '.join(problems)}
    backend = os.environ.get('EVOLVE_BACKEND', 'plain')
    try:
        out = subprocess.run([sys.executable, '-B', os.path.join(LESSON, 'score.py'), program_path,
                              '--backend', backend], capture_output=True, text=True, timeout=60, cwd=LESSON)
        result = json.loads(out.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        return {'combined_score': 0.0, 'error': 'scorer timed out or printed nothing'}
    result['combined_score'] = float(result.get('score', 0.0))
    return result

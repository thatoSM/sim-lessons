"""Lesson 12: evolve the waypoint follower with a small local language model.

The loop (this is the whole idea of OpenEvolve / AlphaEvolve, shrunk to one page):
  1. pick a good program (the "parent")        4. SCORE it in the simulator, in its own process
  2. ask the model to improve it               5. keep it if it is good, remember the number
  3. reject unsafe or broken code               6. repeat, until a cap says stop

Run:  python3 evolve.py --backend plain            (fast, no ROS; works on Windows too)
      python3 evolve.py --backend ros              (headless Gazebo, see score_ros.py)
      python3 evolve.py --llm mock                 (no model at all: tests the loop)
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time

import guard
from ollama_client import DEFAULT_MODEL, DEFAULT_URL, LLMError, OllamaClient

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = '# EVOLVE-BLOCK-START', '# EVOLVE-BLOCK-END'

SYSTEM = """You improve a robot waypoint-follower written in Python.
Reply with ONE ```python code block that replaces the code between the EVOLVE-BLOCK markers. Nothing else.
Rules: keep `class Controller` with __init__(self, waypoints) and update(self, x, y, yaw, dt).
update returns (forward_speed, turn_rate, reached_flag). No imports (math is already imported).
MAX_SPEED is 0.4 m/s and MAX_TURN is 1.5 rad/s; values above are clamped. The robot has delayed, sluggish motors."""


def split_template(text):
    """Return (before, block, after) around the EVOLVE-BLOCK markers."""
    a, b = text.index(START), text.index(END)
    return text[:a + len(START)] + '\n', text[a + len(START) + 1:b], text[b:]


def extract_code(reply):
    """Take the first fenced code block out of the model's answer, or None."""
    m = re.search(r'```(?:python|py)?\s*\n(.*?)```', reply, re.S)
    if m:
        return m.group(1).rstrip() + '\n'
    return None


def build_prompt(parent, history):
    r = parent['result']
    lines = [
        f"Current score: {r['score']} out of 100. It reached {r['reached']} of {r['of']} waypoints "
        f"in {r['time_s']} s and drove {r['driven_m']} m (the ideal is {r['ideal_m']} m at 0.4 m/s, "
        f"so about {round(r['ideal_m'] / 0.4, 1)} s).",
        'Score = 50 for reaching waypoints in order, 35 for finishing fast, 15 for driving straight.',
        'Make ONE focused change that should raise the score (for example gains, slowing down less, '
        'turning before driving, or rounding corners).',
    ]
    if history:
        lines.append('Recent attempts: ' + '; '.join(history[-5:]))
    lines.append('Current code:\n```python\n' + parent['block'] + '```')
    return '\n'.join(lines)


class MockLLM:
    """No model needed: the first two answers are deliberately bad, the third changes the logic, the rest are random gain tweaks.

    CI uses this, so the loop, the rejection rules and the scoring are tested without Ollama.
    """

    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self.calls = 0

    def generate(self, system, prompt, temperature=0.8):
        self.calls += 1
        code = extract_code(prompt) or ''
        if self.calls == 1:
            return '```python\nimport os\nclass Controller:\n    def __init__(self, waypoints): pass\n    def update(self, x, y, yaw, dt): return 0, 0, False\n```'
        if self.calls == 2:
            return 'Sure! Here is the code:\n```python\nclass Controller(:\n```'
        if self.calls == 3:  # a structural change (not always a good one: the scorer decides)
            code = code.replace('min(MAX_SPEED, 1.0 * distance)', 'MAX_SPEED')
        code = re.sub(r'self\.kp = ([0-9.]+)', lambda m: f'self.kp = {float(m.group(1)) * self.rng.choice([0.7, 1.0, 1.4]):.2f}', code)
        code = re.sub(r'self\.kd = ([0-9.]+)', lambda m: f'self.kd = {float(m.group(1)) * self.rng.choice([0.5, 1.0, 2.0]):.2f}', code)
        return '```python\n' + code + '```'


def run_scorer(path, backend, route, timeout):
    """Score a file in a separate process. Returns a result dict; a crash or timeout scores 0."""
    cmd = [sys.executable, '-B', os.path.join(HERE, 'score.py'), path, '--backend', backend, '--route', route]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=HERE)
        return json.loads(out.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return {'score': 0.0, 'error': f'timeout after {timeout} s'}
    except (ValueError, IndexError):
        return {'score': 0.0, 'error': 'scorer printed nothing useful: ' + (out.stderr or '')[-200:]}


def evolve(llm, backend, route, budget, cooler, out_dir, pause=3.0, log=print, sleep=time.sleep,
           scorer=run_scorer, seed=0):
    rng = random.Random(seed)
    with open(os.path.join(HERE, 'follower.py')) as f:
        template = f.read()
    before, start_block, after = split_template(template)
    cand_dir = os.path.join(out_dir, 'candidates')
    os.makedirs(cand_dir, exist_ok=True)
    timeout = 60 if backend == 'plain' else 200
    log_file = open(os.path.join(out_dir, 'evolve_log.jsonl'), 'w')

    def score_block(block, name):
        path = os.path.join(cand_dir, name)
        with open(path, 'w') as f:
            f.write(before + block + after)
        return path, scorer(path, backend, route, timeout)

    log(f'scoring the starting program ({backend} backend, route {route}) ...')
    base_path, base = score_block(start_block, 'cand_0000.py')
    if 'error' in base:
        raise RuntimeError('the starting program does not score: ' + base['error'])
    population = [{'block': start_block, 'result': base, 'path': base_path}]
    history = []
    log(f"start: score {base['score']}  ({base['time_s']} s, {base['driven_m']} m)")
    stop = None
    while True:
        stop = budget.stop_reason()
        if stop:
            break
        try:
            cooler.wait_if_hot()
        except guard.Cooler.Overheated as e:
            stop = f'stopped for safety: {e}'
            break
        budget.used += 1
        i = budget.used
        ranked = sorted(population, key=lambda p: -p['result']['score'])
        parent = ranked[0] if rng.random() < 0.7 else rng.choice(ranked[:3])
        try:
            reply = llm.generate(SYSTEM, build_prompt(parent, history))
        except LLMError as e:
            stop = f'model problem: {e}'
            break
        code = extract_code(reply)
        problems = ['no code block in the answer'] if code is None else guard.check_block(code)
        entry = {'iteration': i}
        if problems:
            entry.update(status='rejected', reasons=problems)
            history.append('rejected (' + problems[0] + ')')
            log(f'[{i:2d}] rejected: {"; ".join(problems)}')
        else:
            path, result = score_block(code, f'cand_{i:04d}.py')
            entry.update(status='scored', file=path, result=result)
            if 'error' in result:
                history.append('crashed (' + result['error'][:60] + ')')
                log(f'[{i:2d}] crashed: {result["error"]}')
            else:
                better = result['score'] > ranked[0]['result']['score']
                population.append({'block': code, 'result': result, 'path': path})
                history.append(f"score {result['score']}" + (' (new best)' if better else ''))
                log(f"[{i:2d}] score {result['score']}{'  <- new best' if better else ''}")
        log_file.write(json.dumps(entry) + '\n')
        log_file.flush()
        sleep(pause)  # WHY: gives the GPU a breather between requests
    best = max(population, key=lambda p: p['result']['score'])
    best_path = os.path.join(out_dir, 'best_follower.py')
    with open(best_path, 'w') as f:
        f.write(before + best['block'] + after)
    log_file.close()
    return {'stop': stop, 'start_score': base['score'], 'best_score': best['result']['score'],
            'best_file': best_path, 'iterations': budget.used}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--backend', choices=['plain', 'ros'], default='plain')
    p.add_argument('--route', default=None)
    p.add_argument('--llm', choices=['ollama', 'mock'], default='ollama')
    p.add_argument('--model', default=DEFAULT_MODEL)
    p.add_argument('--url', default=os.environ.get('OLLAMA_URL', DEFAULT_URL))
    p.add_argument('--iterations', type=int, default=12, help=f'default 12, hard max {guard.HARD_MAX_ITERATIONS}')
    p.add_argument('--minutes', type=float, default=20.0, help=f'default 20, hard max {guard.HARD_MAX_MINUTES:.0f}')
    p.add_argument('--pause', type=float, default=3.0, help='seconds to rest between iterations')
    p.add_argument('--out', default=os.path.join(HERE, 'out'))
    p.add_argument('--seed', type=int, default=0)
    args = p.parse_args(argv)

    route = args.route or ('square' if args.backend == 'plain' else 'short')
    budget = guard.Budget(args.iterations, args.minutes)
    if budget.clamped:
        print(f'note: limits lowered to the hard maximums ({guard.HARD_MAX_ITERATIONS} iterations, '
              f'{guard.HARD_MAX_MINUTES:.0f} minutes)')
    llm = MockLLM(args.seed) if args.llm == 'mock' else OllamaClient(args.url, args.model)
    info = guard.read_gpu()
    if info:
        print(f'GPU: {info[0]} C, {info[1]}/{info[2]} MiB VRAM used (pauses at {guard.TEMP_LIMIT_C} C)')
    try:
        summary = evolve(llm, args.backend, route, budget, guard.Cooler(), args.out, args.pause, seed=args.seed)
    except RuntimeError as e:
        print('error:', e)
        return 1
    print(f"\nstopped: {summary['stop']}")
    print(f"score {summary['start_score']} -> {summary['best_score']} in {summary['iterations']} iterations")
    print(f"best program: {summary['best_file']}")
    return 1 if summary['stop'] and summary['stop'].startswith(('model problem', 'stopped for safety')) else 0


if __name__ == '__main__':
    sys.exit(main())

"""Safety rails: what evolved code may contain, how long the run may last, and the GPU temperature.

None of this is clever on purpose. Short rules you can read in one sitting.
"""
import ast
import shutil
import subprocess
import time

# ---- Hard limits. The command line can lower these but never raise them. ---------------------------
HARD_MAX_ITERATIONS = 40
HARD_MAX_MINUTES = 60.0
TEMP_LIMIT_C = 80      # at or above this, pause
TEMP_RESUME_C = 74     # resume only when it is back below this
MAX_COOL_WAIT_S = 300  # still hot after this long: stop the whole run

FORBIDDEN_NAMES = {
    'open', 'exec', 'eval', 'compile', '__import__', 'input', 'globals', 'locals', 'vars',
    'getattr', 'setattr', 'delattr', 'breakpoint', 'os', 'sys', 'subprocess', 'socket', 'shutil',
    'importlib', 'builtins', 'pathlib',
}
MAX_BLOCK_LINES = 150


def check_block(code):
    """Return a list of reasons to reject this code (an empty list means it passed).

    This is a tripwire for a small model that makes silly mistakes, NOT a security sandbox. The real
    protection is that you only run it on your own PC, in a separate process with a time limit.
    """
    problems = []
    if code.count('\n') + 1 > MAX_BLOCK_LINES:
        problems.append(f'too long (over {MAX_BLOCK_LINES} lines)')
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f'syntax error: {e.msg} (line {e.lineno})']
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Controller']
    if not classes:
        problems.append('no class named Controller')
    else:
        methods = {n.name for n in classes[0].body if isinstance(n, ast.FunctionDef)}
        for need in ('__init__', 'update'):
            if need not in methods:
                problems.append(f'Controller has no {need}()')
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            problems.append('imports are not allowed (math is already imported)')
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            problems.append(f'forbidden name: {node.id}')
        elif isinstance(node, ast.Attribute) and (node.attr.startswith('__') or node.attr in FORBIDDEN_NAMES):
            problems.append(f'forbidden attribute: {node.attr}')
    return sorted(set(problems))


class Budget:
    """Stops the run: too many iterations, too much wall-clock time. Both have hard maximums."""

    def __init__(self, iterations, minutes, clock=time.monotonic):
        self.clock = clock
        self.iterations = min(int(iterations), HARD_MAX_ITERATIONS)
        self.seconds = min(float(minutes), HARD_MAX_MINUTES) * 60.0
        self.clamped = iterations > HARD_MAX_ITERATIONS or minutes > HARD_MAX_MINUTES
        self.start = clock()
        self.used = 0

    def stop_reason(self):
        if self.used >= self.iterations:
            return f'reached the iteration cap ({self.iterations})'
        if self.clock() - self.start >= self.seconds:
            return f'reached the time cap ({self.seconds / 60:.0f} minutes)'
        return None


def read_gpu(runner=subprocess.run):
    """Return (temperature C, VRAM used MiB, VRAM total MiB), or None if there is no nvidia-smi."""
    exe = shutil.which('nvidia-smi')
    if exe is None:
        return None
    try:
        out = runner([exe, '--query-gpu=temperature.gpu,memory.used,memory.total',
                      '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10)
        first = out.stdout.strip().splitlines()[0]
        t, used, total = (int(float(v)) for v in first.split(','))
        return t, used, total
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


class Cooler:
    """Call wait_if_hot() before every heavy step. Raises Overheated if the GPU will not cool down."""

    class Overheated(RuntimeError):
        pass

    def __init__(self, read=read_gpu, sleep=time.sleep, log=print):
        self.read, self.sleep, self.log = read, sleep, log
        self.warned_missing = False

    def wait_if_hot(self):
        info = self.read()
        if info is None:
            if not self.warned_missing:
                self.warned_missing = True
                self.log('warning: cannot read the GPU temperature (no nvidia-smi), so the 80 C check is OFF. '
                         'Keep the caps small and watch the case fan.')
            return
        waited = 0
        while info is not None and info[0] >= TEMP_LIMIT_C:
            if waited >= MAX_COOL_WAIT_S:
                raise Cooler.Overheated(f'GPU still at {info[0]} C after {waited} s of waiting')
            self.log(f'GPU is {info[0]} C (limit {TEMP_LIMIT_C}). Pausing 15 s to cool down...')
            self.sleep(15)
            waited += 15
            info = self.read()
            if info is not None and info[0] < TEMP_RESUME_C:
                break

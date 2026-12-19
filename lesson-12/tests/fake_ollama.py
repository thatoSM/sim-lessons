"""A tiny fake Ollama server for tests: answers /api/chat and /v1/chat/completions with a code block.

It records every request body so tests can check what a client sent (model name, keep_alive ...).
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

CODE = '''class Controller:
    def __init__(self, waypoints):
        self.waypoints = list(waypoints)
        self.index = 0
        self.kp = 1.5
        self.kd = 0.5
        self.tolerance = 0.1
        self.prev_error = None

    @property
    def done(self):
        return self.index >= len(self.waypoints)

    def update(self, x, y, yaw, dt):
        if self.done:
            return 0.0, 0.0, False
        gx, gy = self.waypoints[self.index]
        dx, dy = gx - x, gy - y
        distance = math.hypot(dx, dy)
        if distance < self.tolerance:
            self.index += 1
            self.prev_error = None
            return 0.0, 0.0, True
        target = math.atan2(dy, dx)
        error = math.atan2(math.sin(target - yaw), math.cos(target - yaw))
        derivative = 0.0 if self.prev_error is None else (error - self.prev_error) / dt
        self.prev_error = error
        turn = self.kp * error + self.kd * derivative
        speed = MAX_SPEED * max(0.0, math.cos(error))
        return speed, turn, False
'''


FULL_FILE = ('import math\n\nMAX_SPEED = 0.4\nMAX_TURN = 1.5\n\n# EVOLVE-BLOCK-START\n' + CODE
             + '# EVOLVE-BLOCK-END\n')


class FakeOllama:
    def __init__(self):
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                outer.requests.append((self.path, body))
                text = 'Here you go:\n```python\n' + CODE + '```\n'
                if self.path != '/api/chat':  # OpenEvolve wants the WHOLE file back, markers included
                    text = 'Here you go:\n```python\n' + FULL_FILE + '```\n'
                if self.path == '/api/chat':
                    out = {'message': {'role': 'assistant', 'content': text}}
                else:
                    out = {'id': 'x', 'object': 'chat.completion', 'created': 0, 'model': body.get('model', ''),
                           'choices': [{'index': 0, 'finish_reason': 'stop',
                                        'message': {'role': 'assistant', 'content': text}}],
                           'usage': {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2}}
                data = json.dumps(out).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *a):
        self.server.shutdown()
        self.server.server_close()



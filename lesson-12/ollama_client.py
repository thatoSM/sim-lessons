"""Talk to a local Ollama server (free, offline). Only the Python standard library.

We use Ollama's own /api/chat (not the OpenAI-style /v1) because only /api/chat accepts `keep_alive`:
the model leaves the GPU 60 seconds after the last request instead of the default 5 minutes.
"""
import json
import urllib.error
import urllib.request

DEFAULT_URL = 'http://localhost:11434'
DEFAULT_MODEL = 'llama3.2:3b'  # about 2 GB; the project rule is no local model over 4B parameters
KEEP_ALIVE = '60s'


class LLMError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, url=DEFAULT_URL, model=DEFAULT_MODEL, timeout=180):
        self.url = url.rstrip('/')
        self.model = model
        self.timeout = timeout

    def generate(self, system, prompt, temperature=0.8):
        body = {
            'model': self.model,
            'stream': False,
            'keep_alive': KEEP_ALIVE,
            'options': {'temperature': temperature, 'num_ctx': 4096, 'num_predict': 1200},
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': prompt}],
        }
        req = urllib.request.Request(self.url + '/api/chat', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.load(resp)['message']['content']
        except urllib.error.HTTPError as e:
            raise LLMError(f'Ollama answered {e.code}: {e.read()[:200]!r}. Is the model pulled? '
                           f'Run: ollama pull {self.model}') from e
        except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
            raise LLMError(f'cannot use Ollama at {self.url}: {e}. Is it running? '
                           'Start it with: ollama serve (or open the Ollama app).') from e

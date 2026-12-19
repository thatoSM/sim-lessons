"""How much memory do the WEIGHTS of a model need? Run: python3 memory_estimate.py

Weights only: parameters x bytes per number. Running a model also needs memory for its working data
(activations, camera images, caches), which this does NOT count and nobody measured on your PC yet.
"""

BYTES = {'float32': 4, 'bfloat16 / float16': 2, '8-bit': 1, '4-bit': 0.5}
MODELS = [
    ('SmolVLA base (published as 450 million)', 450e6),
    ('llama3.2:3b (what Ollama runs for Jarvis)', 3.2e9),
]
VRAM_GB = 6.0  # GTX 1660 SUPER


def weights_gb(params, bytes_per_number):
    return params * bytes_per_number / 1e9


def table():
    rows = []
    for name, params in MODELS:
        for fmt, nbytes in BYTES.items():
            rows.append((name, fmt, weights_gb(params, nbytes)))
    return rows


if __name__ == '__main__':
    print(f'Weights only, in GB (your GPU has {VRAM_GB:.0f} GB, and Windows itself uses some of it):')
    for name, fmt, gb in table():
        print(f'  {name:46s} {fmt:20s} {gb:5.2f} GB')
    print('\nBoth models loaded at once (SmolVLA bfloat16 + llama3.2:3b 4-bit, weights only): '
          f'{weights_gb(450e6, 2) + weights_gb(3.2e9, 0.5):.1f} GB')

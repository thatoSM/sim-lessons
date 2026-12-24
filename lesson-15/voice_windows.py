"""Lesson 15, runs on WINDOWS: listen to the microphone, turn speech into text, send it to commander.py.

Speech-to-text runs on the CPU, so it uses none of your graphics memory. Press Enter here to stop the
robot at once (speaking "stop" takes about a second to be understood).
    python voice_windows.py                (English, the model downloads once, about 150 MB)
    python voice_windows.py --test         (only print what it hears; no robot needed)
"""
import argparse
import collections
import queue
import socket
import sys
import threading

RATE, BLOCK = 16000, 1600  # 0.1 s blocks
HELLO = 'voice-robot 1'
END_BLOCKS = 5             # half a second of quiet ends a sentence
MAX_BLOCKS = 80            # 8 seconds


class Splitter:
    """Cut a stream of audio blocks into sentences by loudness. Plain Python so it can be tested."""

    def __init__(self, threshold):
        self.threshold = threshold
        self.before = collections.deque(maxlen=3)  # keeps the start of the first word
        self.speech, self.quiet = [], 0

    def add(self, block, loudness):
        """Return the blocks of a finished sentence, or None."""
        loud = loudness >= self.threshold
        if not self.speech:
            if loud:
                self.speech = [*self.before, block]
                self.quiet = 0
            else:
                self.before.append(block)
            return None
        self.speech.append(block)
        self.quiet = 0 if loud else self.quiet + 1
        if self.quiet >= END_BLOCKS or len(self.speech) >= MAX_BLOCKS:
            sentence, self.speech = self.speech, []
            self.before.clear()
            return sentence
        return None


def threshold_from(noise_levels):
    """Loud enough to be speech: three times the room noise, but never below a tiny minimum."""
    typical = sorted(noise_levels)[len(noise_levels) // 2]
    return max(typical * 3, 0.002)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--model', default='base.en', help='tiny.en is faster, small.en more accurate')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()

    import numpy as np
    import sounddevice as sd
    from faster_whisper import WhisperModel

    print('Loading speech-to-text (CPU)...')
    model = WhisperModel(args.model, device='cpu', compute_type='int8')

    connection = None
    lock = threading.Lock()

    def send(text):
        if connection:
            with lock:
                connection.sendall((text + '\n').encode())

    if not args.test:
        try:
            connection = socket.create_connection(('127.0.0.1', args.port), timeout=5)
        except OSError:
            sys.exit('Cannot reach the robot. In Ubuntu, start:  python3 commander.py --listen')
        connection.settimeout(None)
        send(HELLO)

        def replies():
            for line in connection.makefile('r', encoding='utf-8', errors='replace'):
                print('  robot:', line.strip())
            print('The robot program closed.')

        def keys():
            for _ in sys.stdin:
                send('stop')

        threading.Thread(target=replies, daemon=True).start()
        threading.Thread(target=keys, daemon=True).start()

    blocks = queue.Queue()
    with sd.InputStream(samplerate=RATE, channels=1, dtype='float32', blocksize=BLOCK,
                        callback=lambda data, *_: blocks.put(data[:, 0].copy())):
        print('Stay quiet for 2 seconds...')
        noise = [float(np.sqrt(np.mean(blocks.get() ** 2))) for _ in range(20)]
        splitter = Splitter(threshold_from(noise))
        print('Listening. Say a command. Press Enter to STOP the robot. Ctrl+C quits.')
        while True:
            block = blocks.get()
            sentence = splitter.add(block, float(np.sqrt(np.mean(block ** 2))))
            if sentence is None:
                continue
            audio = np.concatenate(sentence)
            audio = audio / max(float(np.abs(audio).max()), 0.05) * 0.9  # WHY: helps a quiet microphone
            segments, _ = model.transcribe(audio, language='en', beam_size=1, condition_on_previous_text=False)
            text = ' '.join(s.text.strip() for s in segments if s.no_speech_prob < 0.6).strip()
            if text:
                print('you:', text)
                send(text)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass

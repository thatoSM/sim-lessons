"""SOLUTION. Try exercise/stop_rule.py yourself first."""
import re
import threading

# WHY 'ema' is always on although Sesotho is a draft: a wrong stop is harmless, a missed stop is not
STOP_PHRASES = ('stop', 'halt', 'wait here', 'cancel that', 'ema', 'emela mona', 'hlakola seo')


def is_stop(text):
    """True if the sentence asks the robot to stop. No AI, no internet."""
    cleaned = ' ' + ' '.join(re.sub(r'[^a-z ]', ' ', text.lower()).split()) + ' '
    # WHY the spaces: "stop" must match as a whole word, not inside "stopwatch"
    return not text.strip() or any(f' {phrase} ' in cleaned for phrase in STOP_PHRASES)


class StopGate:
    """Every command gets a ticket. A stop makes all older tickets worthless.

    So an answer the AI sends back AFTER you said stop can never move the robot.
    """

    def __init__(self):
        self._count = 0
        self._lock = threading.Lock()

    def ticket(self):
        with self._lock:
            return self._count

    def press(self):
        with self._lock:
            self._count += 1

    def allows(self, ticket):
        with self._lock:
            return ticket == self._count

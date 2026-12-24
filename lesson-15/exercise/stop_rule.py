"""EXERCISE 2: the stop rule. The robot will not start until this file is right. See EXERCISE.md."""


def is_stop(text):
    """True if the sentence asks the robot to stop. An empty line (just Enter) is also a stop."""
    # TODO 1
    return False


class StopGate:
    """Every command gets a ticket. A stop makes all older tickets worthless."""

    def __init__(self):
        pass  # TODO 2

    def ticket(self):
        """The ticket for a command that arrives now."""
        return 0  # TODO 2

    def press(self):
        """Stop was said."""
        # TODO 2

    def allows(self, ticket):
        """May a command with this ticket still move the robot?"""
        return False  # TODO 2

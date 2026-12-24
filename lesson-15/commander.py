#!/usr/bin/env python3
"""Lesson 15: say or type a command, get a checked plan, watch the simulated robot do it.

    python3 commander.py --solution --dry-run    (no ROS: see the plans; try this first)
    python3 commander.py                         (your checker and stop rule; sim.launch.py must be running)
Options: --solution use the solution files, --dry-run do not move, --no-ai only the rules,
--listen also accept commands from voice_windows.py, --sesotho-draft also match the unchecked Sesotho.
Type a command and press Enter. An EMPTY line (just Enter) is a stop.
"""
import argparse
import queue
import socket
import sys
import threading

import rules
import safety
from ai import Gemini, think
from places import PLACES
from robot import DryRunRobot, Ros2Robot

PORT = 8765
HELLO = 'voice-robot 1'  # WHY: a web page in your browser cannot fake being our voice program


class Commander:
    def __init__(self, robot, checker, stop_rule, ai=None, phrases=None, output=print):
        self.robot, self.checker, self.stop_rule, self.ai = robot, checker, stop_rule, ai
        self.phrases = phrases if phrases is not None else rules.load_phrases()
        self.output = output
        self.gate = stop_rule.StopGate()
        self.queue = queue.Queue()
        self.listeners = []
        self.last_place = None  # where "continue" goes

    def tell(self, text):
        self.output(text)
        for send in list(self.listeners):
            send(text)

    def hear(self, text):
        """Called for every line, the moment it arrives. It must never wait for anything."""
        text = text.strip()
        if self.stop_rule.is_stop(text):  # no AI, no queue, no checker
            self.gate.press()
            self.tell('STOP')
            return
        self.queue.put((text, self.gate.ticket()))

    def handle(self, text, ticket):
        """One command: plan, check, move. Returns 'ran', 'refused', 'stopped' or 'failed'."""
        def keep_going():
            return self.gate.allows(ticket)

        if not keep_going():
            return 'stopped'
        plan, who = think(text, self.ai, self.phrases, self.last_place)
        if not keep_going():
            self.tell(f'Dropped "{text}": you said stop.')
            return 'stopped'
        if plan is None:
            self.tell(f'I do not understand "{text}".')
            return 'refused'
        allowed, why = self.checker.check(plan)  # the whole plan, BEFORE anything moves
        if not allowed:
            self.tell(f'REFUSED, the robot will not move: {why}')
            return 'refused'
        self.tell(f'Plan from {who}: {plan}')
        for step in plan:
            if not keep_going():
                return 'stopped'
            action, args = step['action'], step['args']
            if action == 'stop':  # nothing is moving between steps: just drop the rest
                return 'stopped'
            if action == 'say':
                self.tell(f'Robot says: {args["text"]}')
                continue
            if action == 'turn':
                ok = self.robot.turn(args['degrees'], keep_going)
            else:  # go_to and come_back
                place = args['place'] if action == 'go_to' else 'home'
                self.last_place = place
                self.tell(f'Driving to {place}...')
                ok = self.robot.go_to(*PLACES[place], keep_going)
                if ok:
                    self.last_place = None
                    self.tell(f'Arrived at {place}.')
            if not ok:
                if not keep_going():
                    return 'stopped'
                self.tell('I could not do that step, so I dropped the rest.')
                return 'failed'
        return 'ran'

    def work(self, done):
        """Do queued commands one at a time until done is set."""
        while not done.is_set():
            try:
                text, ticket = self.queue.get(timeout=0.1)
            except queue.Empty:
                continue
            if ticket is None:  # the keyboard closed and everything before it is done
                done.set()
                continue
            try:
                self.handle(text, ticket)
            except Exception as e:  # noqa: BLE001
                self.gate.press()
                self.tell(f'Something broke, so I stopped: {type(e).__name__}: {e}')


def serve(commander, port=PORT):
    """Accept lines from voice_windows.py. Only this computer (127.0.0.1) can connect."""
    server = socket.create_server(('127.0.0.1', port))

    def client(connection):
        with connection, connection.makefile('r', encoding='utf-8', errors='replace') as lines:
            if lines.readline().strip() != HELLO:
                return

            def send(text):
                try:
                    connection.sendall((text + '\n').encode())
                except OSError:
                    pass

            commander.listeners.append(send)
            send('connected')
            try:
                for line in lines:
                    commander.hear(line[:500])
            except OSError:  # the other side vanished
                pass
            finally:
                commander.listeners.remove(send)
                commander.hear('stop')  # WHY: if the voice program dies, nobody can say stop by voice

    def accept():
        while True:
            try:
                connection, _ = server.accept()
            except OSError:
                return
            threading.Thread(target=client, args=(connection,), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ('--solution', '--dry-run', '--no-ai', '--listen', '--sesotho-draft'):
        parser.add_argument(flag, action='store_true')
    parser.add_argument('--port', type=int, default=PORT)
    args = parser.parse_args()

    folder = safety.SOLUTION if args.solution else safety.EXERCISE
    checker, stop_rule = safety.load(folder, 'checker'), safety.load(folder, 'stop_rule')
    # A robot without a working stop rule must not move; an unwritten checker refuses everything by itself
    if safety.stop_problems(stop_rule):
        sys.exit('Your stop rule is not finished (python3 check_exercise.py). Not starting.\n'
                 'To watch the finished demo first, add --solution')
    if not args.dry_run and safety.checker_problems(checker):
        sys.exit('Your plan checker is not finished (python3 check_exercise.py). Not moving a robot.\n'
                 'Add --solution to watch the demo, or --dry-run to try your checker without moving.')

    ai = None
    if not args.no_ai:
        try:
            ai = Gemini()
        except Exception as e:  # noqa: BLE001
            print(f'No AI ({e}). The simple rules will handle commands.')
    if args.sesotho_draft:
        print('Sesotho is a DRAFT that no first-language speaker has checked yet.')

    robot = DryRunRobot() if args.dry_run else Ros2Robot()
    commander = Commander(robot, checker, stop_rule, ai, rules.load_phrases(args.sesotho_draft))
    done = threading.Event()
    if args.listen:
        serve(commander, args.port)

    def keyboard():
        for line in sys.stdin:
            commander.hear(line)
        if not args.listen:  # end of typing: finish what is queued, then quit
            commander.queue.put(('', None))

    threading.Thread(target=keyboard, daemon=True).start()
    print('Ready. Type a command, e.g. "go to the kitchen". Just Enter = stop. Ctrl+C = quit.')
    worker = threading.Thread(target=commander.work, args=(done,))  # all robot calls stay in this thread
    worker.start()
    try:
        while worker.is_alive():
            worker.join(0.2)
    except KeyboardInterrupt:
        print('\nStopping.')
        commander.gate.press()
    finally:
        done.set()
        worker.join()
        robot.close()


if __name__ == '__main__':
    main()

"""A toy that shows the SHAPE of a vision-language-action (VLA) policy, with no neural network.

Real VLAs (such as SmolVLA) take camera images, the robot's state and a sentence, and return an
"action chunk": the next N actions at once. Running the model is slow, so robots drive the chunk while the
next one is being computed ("asynchronous inference"). This file simulates exactly that timing with a
pretend model that is only a proportional controller, so you can see why chunking helps.

Time is counted in steps of 0.1 s, not wall-clock time, so the results are the same on every PC.
"""
import math

STEP_S = 0.1
MAX_SPEED = 0.4  # m/s    same limits as the Lesson 5 follower; every action is clamped to them
MAX_TURN = 1.5   # rad/s
PLACES = {'kitchen': (1.0, 1.0), 'door': (2.0, 0.0), 'charger': (0.0, 1.5)}


def clamp(value, limit):
    if not isinstance(value, (int, float)) or value != value:
        return 0.0
    return max(-limit, min(limit, float(value)))


def toy_policy(pose, instruction, chunk_size):
    """The pretend model. Returns a list of chunk_size (speed, turn) actions, or [] if it does not understand.

    It predicts where it will be after each action and keeps steering, like a real policy that has learned
    to output a smooth trajectory. It never sees newer observations while the chunk is being driven.
    """
    target = None
    for name, xy in PLACES.items():
        if name in instruction.lower():
            target = xy
    if target is None:
        return []  # WHY empty: a policy that does not understand should do nothing, not guess
    x, y, yaw = pose
    chunk = []
    for _ in range(chunk_size):
        dx, dy = target[0] - x, target[1] - y
        dist = math.hypot(dx, dy)
        if dist < 0.1:
            chunk.append((0.0, 0.0))
            continue
        err = math.atan2(math.sin(math.atan2(dy, dx) - yaw), math.cos(math.atan2(dy, dx) - yaw))
        v = clamp(min(MAX_SPEED, dist) * max(0.0, math.cos(err)), MAX_SPEED)
        w = clamp(2.0 * err, MAX_TURN)
        chunk.append((v, w))
        x += v * math.cos(yaw) * STEP_S
        y += v * math.sin(yaw) * STEP_S
        yaw += w * STEP_S
    return chunk


def should_request(queue_len, in_flight, threshold):
    """Decide whether to ask the model for a new chunk now. Lesson exercise: see exercise/."""
    return (not in_flight) and queue_len <= threshold


def run(instruction, chunk_size=10, latency_steps=5, threshold=0, decide=should_request, max_steps=600,
        policy=toy_policy):
    """Drive the pretend robot to the place named in the instruction.

    threshold=0  : synchronous: ask for the next chunk only when the queue is empty (the robot waits).
    threshold>0  : asynchronous: ask earlier, while there are still actions left to drive.
    Returns a dict: steps taken, idle steps (queue empty, robot standing still), arrived, distance left.
    """
    x = y = yaw = 0.0
    queue = []
    in_flight = None  # (arrival step, chunk)
    idle = 0
    target = None
    for name, xy in PLACES.items():
        if name in instruction.lower():
            target = xy
    for step in range(max_steps):
        if in_flight and step >= in_flight[0]:
            queue.extend(in_flight[1])
            in_flight = None
        if decide(len(queue), in_flight is not None, threshold):
            # The model sees the pose NOW but its answer arrives latency_steps later (stale by then)
            in_flight = (step + latency_steps, policy((x, y, yaw), instruction, chunk_size))
        if queue:
            v, w = queue.pop(0)
            v, w = clamp(v, MAX_SPEED), clamp(w, MAX_TURN)
            x += v * math.cos(yaw) * STEP_S
            y += v * math.sin(yaw) * STEP_S
            yaw += w * STEP_S
        else:
            idle += 1
        if target and math.hypot(target[0] - x, target[1] - y) < 0.15:
            return {'arrived': True, 'steps': step + 1, 'idle': idle, 'left_m': 0.0}
    left = math.hypot(target[0] - x, target[1] - y) if target else float('nan')
    return {'arrived': False, 'steps': max_steps, 'idle': idle, 'left_m': round(left, 2)}


if __name__ == '__main__':
    print('instruction: "go to the kitchen"   (1 step = 0.1 s, the model needs 0.5 s per chunk of 1.0 s)')
    for label, thr in [('synchronous (wait for the model)', 0), ('asynchronous (ask early)', 5)]:
        r = run('go to the kitchen', threshold=thr)
        print(f"{label:34s} arrived={r['arrived']} in {r['steps'] / 10:.1f} s, "
              f"standing still {r['idle'] / 10:.1f} s")
    print('instruction: "dance"  ->', run('dance', max_steps=50))

"""Check your reward function WITHOUT ROS. Run from the lesson-8 folder: python3 check_exercise.py

Step 1 checks the reward on three tiny cases. Step 2 trains a robot with YOUR reward for 60 000 steps
(about 15 seconds) and tests it on 30 random goals.
Pass a different file to check another version: python3 check_exercise.py some_file.py
"""
import importlib.util
import math
import sys

import env


def load(path):
    spec = importlib.util.spec_from_file_location('reward', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_cases(fn):
    problems = []
    if not fn(1.0, 0.99, 0.0) > 0:
        problems.append('getting closer should give a positive reward (TODO 1 and 2)')
    if not fn(1.0, 1.01, 0.0) < 0:
        problems.append('getting farther away should give a negative reward (TODO 1)')
    if not fn(1.0, 1.0, 0.0) < 0:
        problems.append('standing still should cost something (TODO 2)')
    if not fn(1.0, 0.99, 1.5) < fn(1.0, 0.99, 0.0):
        problems.append('turning hard should be paid less than driving straight (TODO 3)')
    return problems


def success_rate(model, episodes=30):
    wins = 0
    e = env.GoToGoalEnv()
    for seed in range(episodes):
        obs, _ = e.reset(seed=1000 + seed)
        done = False
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, _, reached, cut, _ = e.step(action)
            done = reached or cut
        wins += reached
    return wins / episodes


if __name__ == '__main__':
    file = sys.argv[1] if len(sys.argv) > 1 else 'exercise/reward.py'
    fn = load(file).reward_fn
    problems = check_cases(fn)
    if problems:
        print('NOT YET:')
        for p in problems:
            print(' -', p)
        sys.exit(1)
    print('reward looks sensible, training a robot with it ...')
    from stable_baselines3 import PPO
    from stable_baselines3.common.env_util import make_vec_env

    env.reward_fn = fn  # WHY: GoToGoalEnv.step looks reward_fn up in env.py each step, so this swaps it
    model = PPO('MlpPolicy', make_vec_env(env.GoToGoalEnv, n_envs=4, seed=0), seed=0, device='cpu',
                n_steps=512, batch_size=256, policy_kwargs={'net_arch': [64, 64]})
    model.learn(total_timesteps=60_000)
    rate = success_rate(model)
    print(f'reached the goal in {rate * 100:.0f}% of 30 random episodes (need 80%)')
    ok = rate >= 0.8 and math.isfinite(rate)
    print('PASS' if ok else 'NOT YET: the robot did not learn to reach goals. Is progress paid enough?')
    sys.exit(0 if ok else 1)

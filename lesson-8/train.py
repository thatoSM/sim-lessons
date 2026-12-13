"""Lesson 8: train a PPO policy. Run: python3 train.py [--steps 150000] [--out models/ppo_goto]

On a CPU this takes a few minutes. The GTX 1660 SUPER is NOT needed: the network is tiny and the
simulation is plain Python, so the GPU would be slower (copying data back and forth).
"""
import argparse
import os
import time

from env import GoToGoalEnv
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--steps', type=int, default=150_000, help='total training steps')
    parser.add_argument('--out', default=os.path.join(HERE, 'models', 'ppo_goto'))
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--envs', type=int, default=4, help='how many robots to train at once')
    args = parser.parse_args()

    # Several copies of the environment give PPO more varied data per update
    vec_env = make_vec_env(GoToGoalEnv, n_envs=args.envs, seed=args.seed)
    model = PPO('MlpPolicy', vec_env, seed=args.seed, device='cpu', verbose=1,
                n_steps=512, batch_size=256, gamma=0.99,
                policy_kwargs={'net_arch': [64, 64]})
    start = time.time()
    model.learn(total_timesteps=args.steps)
    print(f'trained {args.steps} steps in {time.time() - start:.0f} s')
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    # WHY exclude: these are pickled numpy arrays that only matter for resuming training, and they
    # stop the file loading on a machine with a different numpy
    model.save(args.out, exclude=['_last_obs', '_last_episode_starts'])
    print(f'saved {args.out}.zip')


if __name__ == '__main__':
    main()

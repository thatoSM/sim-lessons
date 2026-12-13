"""Lesson 11: train a PPO policy on RANDOMISED robots. Run: python3 train_dr.py [--steps 400000] [--strength 2.0]

--strength 0 gives the same training as Lesson 8 (a perfect robot). The default 2.0 trains on robots
twice as imperfect as the ones compare_dr.py calls "realistic": train wider than you test. About a minute on a CPU; no GPU needed.
"""
import argparse
import os
import time

from env_dr import RealisticGoToEnv
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--steps', type=int, default=400_000)
    parser.add_argument('--strength', type=float, default=2.0, help='0 = perfect robot, 1 = realistic range, 2 = harsh')
    parser.add_argument('--out', default=os.path.join(HERE, 'models', 'ppo_dr'))
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--envs', type=int, default=4)
    args = parser.parse_args()

    env_kwargs = {'randomise': args.strength > 0, 'strength': args.strength}
    vec_env = make_vec_env(RealisticGoToEnv, n_envs=args.envs, seed=args.seed, env_kwargs=env_kwargs)
    model = PPO('MlpPolicy', vec_env, seed=args.seed, device='cpu', verbose=1,
                n_steps=512, batch_size=256, policy_kwargs={'net_arch': [64, 64]})
    start = time.time()
    model.learn(total_timesteps=args.steps)
    print(f'trained {args.steps} steps in {time.time() - start:.0f} s')
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    model.save(args.out, exclude=['_last_obs', '_last_episode_starts'])  # see Lesson 8 train.py for why
    print(f'saved {args.out}.zip')


if __name__ == '__main__':
    main()

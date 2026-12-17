"""Train independent agents. This file never reads evaluation trajectories."""
import argparse
import time
import numpy as np
from agent import QLearningAgent
from environment import TrackingEnvironment, PATTERNS
from common import SEEDS, RESULTS, model_path, write_csv, write_json, summarize, pyplot


def train_one(seed, alpha=.1, episodes=300, steps=240, output=True):
    agent = QLearningAgent(alpha=alpha, seed=seed)
    schedule_rng = np.random.default_rng(seed+10000)
    logs = []
    started = time.perf_counter()
    for episode in range(episodes):
        # A disjoint numerical range reserves all test seeds >= 1,000,000.
        trajectory_seed = int(schedule_rng.integers(0, 900000))
        pattern = PATTERNS[episode % len(PATTERNS)]
        env = TrackingEnvironment(pattern, trajectory_seed, steps)
        obs = env.observation
        epsilon = .05 + .85*max(0, 1-episode/(episodes*.85))
        infos = []
        for _ in range(steps):
            action = agent.act(obs, epsilon)
            next_obs, reward, done, info = env.step(action)
            agent.update(obs, action, reward, next_obs, done)
            infos.append(info)
            obs = next_obs
        logs.append(dict(episode=episode+1, seed=seed, alpha=alpha,
                         pattern=pattern, trajectory_seed=trajectory_seed,
                         epsilon=epsilon, **summarize(infos)))
        if (episode+1) % 100 == 0:
            print(f'alpha={alpha:g} seed={seed} episode={episode+1}/{episodes}', flush=True)
    metadata = dict(seed=seed, alpha=alpha, episodes=episodes, steps=steps,
                    gamma=agent.gamma, elapsed_seconds=time.perf_counter()-started,
                    visited_states=int(np.count_nonzero(agent.visits.sum(axis=1))),
                    algorithm='tabular Q-learning', training_seed_upper_bound=900000)
    if output:
        agent.save(model_path(seed, alpha), metadata)
        write_csv(RESULTS/f'train_seed{seed}_alpha{alpha:g}.csv', logs)
        write_json(RESULTS/f'train_seed{seed}_alpha{alpha:g}.json', metadata)
    return agent, logs


def plot_learning(log_sets, path, title):
    plt = pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for label, logs in log_sets:
        window = min(20, len(logs))
        for ax, metric in zip(axes, ('cumulative_reward', 'mean_error_px')):
            values = np.array([row[metric] for row in logs])
            smooth = np.convolve(values, np.ones(window)/window, mode='valid')
            ax.plot(np.arange(window, len(values)+1), smooth, label=label)
            ax.set_xlabel('Training episode')
    axes[0].set_ylabel('Episode reward (20-episode moving mean)')
    axes[1].set_ylabel('Tracking error, px (20-episode moving mean)')
    axes[0].legend()
    fig.suptitle(title+' | exploratory training episodes')
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episodes', type=int, default=300)
    parser.add_argument('--steps', type=int, default=240)
    args = parser.parse_args()
    if args.episodes < 1 or args.steps < 1:
        parser.error('episodes and steps must be positive')
    curves = []
    for seed in SEEDS:
        _, logs = train_one(seed, episodes=args.episodes, steps=args.steps)
        curves.append((f'seed {seed}', logs))
    plot_learning(curves, RESULTS/'learning_curves.png', 'Q-learning, alpha=0.1')


if __name__ == '__main__':
    main()

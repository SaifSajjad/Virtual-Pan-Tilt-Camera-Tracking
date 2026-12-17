"""Controlled learning-rate sweep with identical seed schedules and budgets."""
import argparse
import csv
import numpy as np
from agent import QLearningAgent
from train import train_one, plot_learning
from evaluate import run_episode, EVAL_SEEDS
from environment import make_trajectory, PATTERNS
from common import ALPHAS, SEEDS, RESULTS, model_path, write_csv, write_json, pyplot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episodes', type=int, default=300)
    parser.add_argument('--steps', type=int, default=240)
    parser.add_argument('--eval-steps', type=int, default=480)
    args = parser.parse_args()
    if min(args.episodes, args.steps, args.eval_steps) < 1:
        parser.error('all budgets must be positive')
    all_logs, scores = {}, []
    for alpha in ALPHAS:
        print(f'Learning-rate experiment: alpha={alpha:g}', flush=True)
        curves = []
        for seed in SEEDS:
            # Reuse the main run only when its actual training budget matches.
            logfile = RESULTS/f'train_seed{seed}_alpha{alpha:g}.csv'
            metadata = RESULTS/f'train_seed{seed}_alpha{alpha:g}.json'
            reuse = False
            if logfile.exists() and metadata.exists() and model_path(seed, alpha).exists():
                import json
                info = json.loads(metadata.read_text())
                reuse = info['episodes'] == args.episodes and info['steps'] == args.steps
            if reuse:
                print(f'  Reusing seed {seed}; evaluating held-out paths', flush=True)
                agent = QLearningAgent.load(model_path(seed, alpha))
                with logfile.open(newline='') as stream:
                    logs = [{k: float(v) if k not in ('pattern',) else v
                             for k, v in row.items()} for row in csv.DictReader(stream)]
            else:
                agent, logs = train_one(seed, alpha, args.episodes, args.steps)
            all_logs[alpha, seed] = logs
            curves.append((f'seed {seed}', logs))
            for pattern in PATTERNS:
                for trajectory_seed in EVAL_SEEDS:
                    metrics, _ = run_episode(agent, make_trajectory(pattern, trajectory_seed, args.eval_steps))
                    scores.append(dict(alpha=alpha, training_seed=seed, pattern=pattern,
                                       trajectory_seed=trajectory_seed, **metrics))
            print(f'  Evaluated alpha={alpha:g}, seed={seed}', flush=True)
        plot_learning(curves, RESULTS/f'learning_alpha{alpha:g}.png', f'Q-learning alpha={alpha:g}')
    write_csv(RESULTS/'alpha_evaluation_episodes.csv', scores)
    summary = []
    for alpha in ALPHAS:
        selected = [r for r in scores if r['alpha'] == alpha]
        row = dict(alpha=alpha)
        for metric in ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements', 'cumulative_reward'):
            row[metric] = float(np.mean([r[metric] for r in selected]))
        summary.append(row)
    write_csv(RESULTS/'alpha_summary.csv', summary)
    write_json(RESULTS/'experiment_config.json', dict(episodes=args.episodes, steps=args.steps,
                evaluation_steps=args.eval_steps, seeds=SEEDS, alphas=ALPHAS,
                note='Alpha 0.1 is the preselected main model; no test-based model selection.'))
    plt = pyplot()
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for alpha in ALPHAS:
        values = np.array([[r['cumulative_reward'] for r in all_logs[alpha, seed]] for seed in SEEDS])
        mean = values.mean(axis=0)
        window = min(20, args.episodes)
        axes[0].plot(np.arange(window, args.episodes+1),
                     np.convolve(mean, np.ones(window)/window, mode='valid'), label=f'alpha {alpha:g}')
    axes[0].set(title='Mean learning curve across 3 seeds', xlabel='Episode', ylabel='Exploratory episode reward')
    axes[0].legend()
    for ax, metric, title in zip(axes[1:], ('mean_error_px', 'cumulative_reward'),
                                ('Held-out mean error (px)', 'Held-out mean episode reward')):
        ax.bar([str(r['alpha']) for r in summary], [r[metric] for r in summary], color=['#43aa8b', '#2878b5', '#ef8a33'])
        ax.set(title=title, xlabel='Learning rate')
    fig.tight_layout()
    fig.savefig(RESULTS/'alpha_experiment.png', dpi=170)
    plt.close(fig)
    report = '# Measured learning-rate experiment\n\n'
    report += (f'Each alpha uses three independent seeds, {args.episodes} episodes per seed '
               f'and {args.steps} steps per training episode. All models are tested on '
               f'the same 48 unseen paths of {args.eval_steps} steps. Main alpha 0.1 '
               'was fixed before evaluation.\n\n')
    report += '| Alpha | Mean error px | Success % | Loss % | Movements | Reward |\n'
    report += '|---|---:|---:|---:|---:|---:|\n'
    for row in summary:
        report += (f"| {row['alpha']:g} | {row['mean_error_px']:.2f} | "
                   f"{100*row['success_rate']:.2f} | {100*row['loss_rate']:.2f} | "
                   f"{row['camera_movements']:.1f} | {row['cumulative_reward']:.2f} |\n")
    report += ('\nThese descriptive results are specific to this budget and state representation. '
               'A larger alpha can learn faster but also make updates less stable. '
               'The test results do not change which model is used for the main comparison.\n')
    (RESULTS/'ALPHA_RESULTS.md').write_text(report, encoding='utf-8')
    print(summary, flush=True)


if __name__ == '__main__':
    main()

"""Paired evaluation on held-out trajectories, with all losses in the metrics."""
import argparse
import hashlib
import numpy as np
from agent import QLearningAgent
from baseline import ProportionalController
from environment import TrackingEnvironment, make_trajectory, PATTERNS
from common import SEEDS, RESULTS, model_path, write_csv, write_json, summarize, pyplot

EVAL_SEEDS = tuple(range(1000000, 1000012))


def run_episode(controller, trajectory):
    env = TrackingEnvironment(trajectory=trajectory)
    infos = []
    for _ in range(env.steps):
        _, _, _, info = env.step(controller.act(env.observation))
        infos.append(info)
    return summarize(infos), infos


def evaluate(steps=480, alpha=.1, save=True):
    agents = {seed: QLearningAgent.load(model_path(seed, alpha)) for seed in SEEDS}
    rows, manifest = [], []
    for pattern in PATTERNS:
        for trajectory_seed in EVAL_SEEDS:
            path = make_trajectory(pattern, trajectory_seed, steps)
            digest = hashlib.sha256(path.tobytes()).hexdigest()
            manifest.append(dict(pattern=pattern, seed=trajectory_seed, sha256=digest))
            controllers = [('Baseline', '', ProportionalController())]
            controllers += [('RL', seed, agent) for seed, agent in agents.items()]
            for name, seed, controller in controllers:
                metrics, _ = run_episode(controller, path)
                rows.append(dict(controller=name, training_seed=seed, alpha=alpha,
                                 pattern=pattern, trajectory_seed=trajectory_seed,
                                 steps=steps, trajectory_sha256=digest, **metrics))
    summary = aggregate(rows)
    if save:
        write_csv(RESULTS/'evaluation_episodes.csv', rows)
        write_csv(RESULTS/'comparison_summary.csv', summary)
        write_json(RESULTS/'evaluation_manifest.json', dict(steps=steps,
                   seeds=list(EVAL_SEEDS), trajectories=manifest,
                   note='Identical trajectory arrays and initial cameras for every controller.'))
        comparison_plot(summary)
        example_plot(agents[42], steps)
        make_report(rows, summary)
    return rows, summary


METRICS = ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements',
           'cumulative_reward')


def aggregate(rows):
    summary = []
    for pattern in (*PATTERNS, 'all'):
        for name in ('Baseline', 'RL'):
            selected = [r for r in rows if r['controller'] == name and
                        (pattern == 'all' or r['pattern'] == pattern)]
            row = dict(pattern=pattern, controller=name, episodes=len(selected))
            for metric in METRICS:
                values = [r[metric] for r in selected]
                row[metric] = float(np.mean(values))
                row[metric+'_std'] = float(np.std(values, ddof=1))
            summary.append(row)
    return summary


def comparison_plot(summary):
    plt = pyplot()
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    labels = ('Mean error (px)', 'Success rate (%)', 'Target loss (%)',
              'Camera movements / episode', 'Cumulative reward / episode')
    x = np.arange(4)
    for ax, metric, label in zip(axes.flat, METRICS, labels):
        for offset, name, color in ((-.19, 'Baseline', '#2878b5'), (.19, 'RL', '#ef8a33')):
            rows = [r for r in summary if r['controller'] == name and r['pattern'] != 'all']
            scale = 100 if 'rate' in metric else 1
            ax.bar(x+offset, [r[metric]*scale for r in rows], .38, label=name, color=color)
            ax.errorbar(x+offset, [r[metric]*scale for r in rows],
                        yerr=[r[metric+'_std']*scale for r in rows], fmt='none',
                        color='#333333', capsize=3)
        ax.set_xticks(x, PATTERNS)
        ax.set_title(label)
    axes.flat[0].legend()
    axes.flat[5].axis('off')
    axes.flat[5].text(0, .8, 'Held-out paired trajectories\n12 seeds × 4 patterns\nRL: 3 independent training seeds\nBars: means; whiskers: episode SD\nSuccess: detected and error <= 40 px', va='top')
    fig.suptitle('Virtual pan-tilt tracking: measured controller comparison')
    fig.tight_layout()
    fig.savefig(RESULTS/'controller_comparison.png', dpi=170)
    plt.close(fig)


def example_plot(agent, steps):
    plt = pyplot()
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
    for ax, pattern in zip(axes.flat, PATTERNS):
        path = make_trajectory(pattern, EVAL_SEEDS[0], steps)
        for name, controller in [('Baseline', ProportionalController()), ('RL seed 42', agent)]:
            _, infos = run_episode(controller, path)
            ax.plot([i['error_px'] for i in infos], label=name, linewidth=1)
        ax.axhline(40, color='gray', linestyle='--', label='Success threshold')
        ax.set(title=pattern, xlabel='Simulation step', ylabel='Error (px)')
    axes.flat[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS/'tracking_examples.png', dpi=170)
    plt.close(fig)


def make_report(rows, summary):
    text = '# Actual evaluation results\n\n'
    text += ('All values below were computed by evaluate.py. Each of 48 unseen paths is replayed '
             'from the same camera position. Baseline has 48 episodes; RL has 144 '
             '(48 paths for each of three independently trained agents).\n\n')
    text += '| Pattern | Controller | Error px | Success % | Loss % | Movements | Reward |\n'
    text += '|---|---|---:|---:|---:|---:|---:|\n'
    for r in summary:
        text += (f"| {r['pattern']} | {r['controller']} | {r['mean_error_px']:.2f} | "
                 f"{100*r['success_rate']:.2f} | {100*r['loss_rate']:.2f} | "
                 f"{r['camera_movements']:.1f} | {r['cumulative_reward']:.2f} |\n")
    text += '\n## Variation between independent RL training runs\n\n'
    text += '| Training seed | Error px | Success % | Loss % | Reward |\n|---|---:|---:|---:|---:|\n'
    for seed in SEEDS:
        subset = [r for r in rows if r['training_seed'] == seed]
        means = {m: np.mean([r[m] for r in subset]) for m in METRICS}
        text += (f"| {seed} | {means['mean_error_px']:.2f} | {100*means['success_rate']:.2f} | "
                 f"{100*means['loss_rate']:.2f} | {means['cumulative_reward']:.2f} |\n")
    overall = {r['controller']: r for r in summary if r['pattern'] == 'all'}
    winner = min(overall, key=lambda name: overall[name]['mean_error_px'])
    text += f'\n{winner} achieved lower average tracking error in this experiment. '
    text += ('This is a finite simulation experiment, not proof of general superiority. '
             'RL results depend on discretization, exploration, training budget and seed. '
             'Training curves contain exploration and cannot directly establish test performance.\n\n'
             'Error includes lost frames using simulator ground truth. Success requires both detection '
             'and error <= 40 px; loss means no HSV detection. These rates are not complements. '
             'Camera movements count actual position changes; attempted commands are also saved. '
             'The camera centre is bounded to x=200..600 and y=150..450, so targets near '
             'world edges cannot be perfectly centred even when visible. '
             'Reward uses the same formula for both controllers. Standard deviations in the CSV '
             'and graph describe episode variation; RL episodes sharing a path are correlated, '
             'so these are not confidence intervals.\n')
    (RESULTS/'RESULTS.md').write_text(text, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--steps', type=int, default=480)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('steps must be positive')
    _, summary = evaluate(steps=args.steps)
    for row in summary:
        if row['pattern'] == 'all':
            print(row)

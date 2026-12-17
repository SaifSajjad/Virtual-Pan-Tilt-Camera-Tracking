"""One final, paired test after validation-only configuration/model freezing."""
import csv
import hashlib
import json
import cv2
import numpy as np
from agent import QLearningAgent
from improved_agent import ImprovedQLearningAgent
from baseline import ProportionalController
from common import ROOT, SEEDS, model_path, write_csv, write_json, pyplot
from environment import PATTERNS, make_trajectory
from evaluate import run_episode, METRICS
from improve import OUT, MODELS, protocol, sha256, PROTOCOL_PATH

CONTROLLERS = ('Baseline', 'Original RL', 'Improved RL')


def aggregate(rows):
    summary = []
    for pattern in (*PATTERNS, 'all'):
        for controller in CONTROLLERS:
            selected = [r for r in rows if r['controller'] == controller and
                        (pattern == 'all' or r['pattern'] == pattern)]
            row = dict(pattern=pattern, controller=controller, episodes=len(selected))
            for metric in METRICS:
                row[metric] = float(np.mean([r[metric] for r in selected]))
                row[metric+'_std'] = float(np.std([r[metric] for r in selected], ddof=1))
            row['geometric_floor_px'] = float(np.mean([r['geometric_floor_px'] for r in selected]))
            summary.append(row)
    return summary


def plots(summary, traces):
    plt = pyplot()
    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    colors = ('#2878b5', '#999999', '#24a68c')
    labels = ('Mean tracking error (px)', 'Success (%)', 'Target loss (%)',
              'Actual camera movements / episode', 'Benchmark reward / episode')
    x = np.arange(4)
    for ax, metric, label in zip(axes.flat, METRICS, labels):
        for index, name in enumerate(CONTROLLERS):
            selected = [r for r in summary if r['controller'] == name and r['pattern'] != 'all']
            scale = 100 if 'rate' in metric else 1
            values = [r[metric]*scale for r in selected]
            ax.bar(x+(index-1)*.26, values, .25, label=name, color=colors[index])
            ax.errorbar(x+(index-1)*.26, values,
                        yerr=[r[metric+'_std']*scale for r in selected],
                        color='#333333', capsize=2, fmt='none')
        ax.set_xticks(x, PATTERNS)
        ax.set_title(label)
        if 'rate' in metric:
            ax.set_ylim(bottom=0)
    axes.flat[0].legend(fontsize=9)
    axes.flat[5].axis('off')
    axes.flat[5].text(0, .9, 'NEW final test set: 48 paired paths\nOriginal RL: 3 training seeds\nImproved RL: 3 training seeds\nWhiskers: episode SD (not confidence intervals)\nRate-axis lower limits clipped at zero\nMetrics and benchmark reward unchanged\nNo test-based selection', va='top')
    fig.suptitle('Validation-selected improvements: final held-out comparison')
    fig.tight_layout()
    fig.savefig(OUT/'controller_comparison.png', dpi=170)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(12, 7))
    for ax, pattern in zip(axes.flat, PATTERNS):
        for name in CONTROLLERS:
            ax.plot(traces[pattern, name], label=name, linewidth=1)
        ax.axhline(40, color='gray', linestyle='--')
        ax.set(title=pattern, xlabel='Simulation step', ylabel='Error (px)')
    axes.flat[0].legend(fontsize=8)
    fig.suptitle('First final test seed; seed 42 shown for both RL versions')
    fig.tight_layout()
    fig.savefig(OUT/'tracking_examples.png', dpi=170)
    plt.close(fig)
    validation_plots()


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def validation_plots():
    plt = pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    rows = read_csv(OUT/'pilot_summary.csv')
    labels = [r['candidate'].replace('_', '\n') for r in rows]
    axes[0].bar(labels, [float(r['mean_error_px']) for r in rows], color='#2878b5')
    axes[0].tick_params(axis='x', labelsize=8)
    axes[0].set(title='Pilot validation (seed 42, candidate budgets equal)', ylabel='Mean error (px)')
    rows = read_csv(OUT/'duration_validation_summary.csv')
    axes[1].plot([int(r['checkpoint']) for r in rows],
                 [float(r['mean_error_px']) for r in rows], marker='o')
    axes[1].set(title='Validation duration selection (all 3 training seeds)',
                xlabel='Checkpoint episode', ylabel='Mean error (px)')
    fig.tight_layout()
    fig.savefig(OUT/'validation_comparison.png', dpi=170)
    plt.close(fig)


def report(rows, summary, frozen):
    config = protocol()
    text = '# Updated measured comparison\n\n'
    text += ('Final test trajectories were not used for configuration or checkpoint selection. '
             'The original published results and all original models remain unchanged. '
             'Both RL versions are rerun on this NEW test set for a paired comparison; '
             'the historical original test is not reused for tuning.\n\n')
    text += (f"Selected candidate: **{frozen['candidate']['name']}**; common checkpoint: "
             f"**{frozen['checkpoint']} episodes × {config['final_steps']} steps**, "
             'seeds 42, 123, 456; alpha=0.1 throughout.\n\n')
    text += '| Pattern | Controller | Error px | Success % | Loss % | Moves | Base reward |\n'
    text += '|---|---|---:|---:|---:|---:|---:|\n'
    for r in summary:
        text += (f"| {r['pattern']} | {r['controller']} | {r['mean_error_px']:.2f} | "
                 f"{100*r['success_rate']:.2f} | {100*r['loss_rate']:.2f} | "
                 f"{r['camera_movements']:.1f} | {r['cumulative_reward']:.2f} |\n")
    text += '\n## Independent training-seed variation on the new test\n\n'
    text += '| Version | Seed | Error px | Success % | Loss % | Base reward |\n|---|---|---:|---:|---:|---:|\n'
    for name in ('Original RL', 'Improved RL'):
        for seed in SEEDS:
            selected = [r for r in rows if r['controller'] == name and r['training_seed'] == seed]
            avg = {m: np.mean([r[m] for r in selected]) for m in METRICS}
            text += (f"| {name} | {seed} | {avg['mean_error_px']:.2f} | "
                     f"{100*avg['success_rate']:.2f} | {100*avg['loss_rate']:.2f} | "
                     f"{avg['cumulative_reward']:.2f} |\n")
    all_rows = {r['controller']: r for r in summary if r['pattern'] == 'all'}
    delta = all_rows['Original RL']['mean_error_px']-all_rows['Improved RL']['mean_error_px']
    text += (f'\nMean error changed by {delta:.2f} px relative to the original RL '
             '(positive means an improvement). ')
    best = min(all_rows, key=lambda name: all_rows[name]['mean_error_px'])
    text += f'{best} had the lowest mean error in this finite experiment.\n\n'
    original, improved, baseline = (all_rows[name] for name in ('Original RL', 'Improved RL', 'Baseline'))
    percent = 100*delta/original['mean_error_px']
    text += (f'The relative mean-error reduction versus original RL is {percent:.2f}%. '
             f"Baseline success is {100*baseline['success_rate']:.2f}% versus "
             f"{100*improved['success_rate']:.2f}% for improved RL; baseline movements are "
             f"{baseline['camera_movements']:.1f} versus {improved['camera_movements']:.1f}. "
             'Thus improved mean error and loss do not imply superiority on every metric. '
             'Success is a thresholded centring metric, whereas mean error includes all steps.\n\n')
    text += ('Benchmark reward is the ORIGINAL environment reward for every controller, '
             'never the shaped training return. Error includes lost frames; success requires '
             'HSV detection and error <=40 px. Moves are actual position changes. '
             'The baseline has 48 episodes; each RL version has 144, equally weighting the '
             'three training seeds. Episode SDs describe variation and are not independent '
             'confidence intervals because controllers share trajectories.\n\n')
    text += (f"The mean geometric lower bound on error is {all_rows['Baseline']['geometric_floor_px']:.2f} px. "
             'This is an additional diagnostic, computed by projecting the true target centre '
             'onto the feasible camera-centre rectangle; it ignores speed limits. It does not '
             'replace or subtract from any reported tracking error.\n\n')
    text += ('Original training used 300×240 steps per seed. Improved models receive more '
             'training and different features; this is a practical system improvement, not a '
             'controlled claim that one modification alone caused the final gain. The equal-budget '
             'pilot comparison and duration selection are in separate validation CSVs. '
             'Pilot configuration selection used seed 42 only, so selection may be noisy; '
             'the final report retains all three independent training seeds without cherry-picking.\n')
    (OUT/'RESULTS.md').write_text(text, encoding='utf-8')


def main():
    config = protocol()
    if (OUT/'evaluation_episodes.csv').exists():
        raise RuntimeError('Final test already evaluated. Refusing to overwrite or retune.')
    frozen = json.loads((OUT/'frozen_selection.json').read_text())
    assert frozen['protocol_sha256'] == sha256(PROTOCOL_PATH)
    assert frozen['baseline_sha256'] == sha256(ROOT/'baseline.py')
    assert sha256(ROOT/'baseline.py') == sha256(ROOT/'archive'/'original_v1'/'baseline.py')
    for seed in SEEDS:
        assert sha256(MODELS/f'q_seed{seed}_alpha0.1.npz') == frozen['model_sha256'][str(seed)]
    controllers = [('Baseline', '', ProportionalController())]
    controllers += [('Original RL', seed, QLearningAgent.load(model_path(seed))) for seed in SEEDS]
    controllers += [('Improved RL', seed, ImprovedQLearningAgent.load(MODELS/f'q_seed{seed}_alpha0.1.npz')) for seed in SEEDS]
    rows, manifest, traces = [], [], {}
    write_json(OUT/'test_started.json', dict(frozen_selection_sha256=sha256(OUT/'frozen_selection.json'),
               protocol_sha256=sha256(PROTOCOL_PATH), note='Models frozen before generating final test paths'))
    for pattern in PATTERNS:
        print('Final test pattern:', pattern, flush=True)
        for trajectory_seed in config['test_seeds']:
            path = make_trajectory(pattern, trajectory_seed, config['test_steps'])
            digest = hashlib.sha256(path.tobytes()).hexdigest()
            manifest.append(dict(pattern=pattern, seed=trajectory_seed, sha256=digest))
            floor = float(np.linalg.norm(path[1:]-np.clip(path[1:], [200, 150], [600, 450]), axis=1).mean())
            for name, seed, controller in controllers:
                metrics, infos = run_episode(controller, path)
                rows.append(dict(controller=name, training_seed=seed, pattern=pattern,
                                 trajectory_seed=trajectory_seed, steps=config['test_steps'],
                                 trajectory_sha256=digest, geometric_floor_px=floor, **metrics))
                if trajectory_seed == config['test_seeds'][0] and seed in ('', 42):
                    traces[pattern, name] = [r['error_px'] for r in infos]
    summary = aggregate(rows)
    write_csv(OUT/'evaluation_episodes.csv', rows)
    write_csv(OUT/'comparison_summary.csv', summary)
    write_json(OUT/'evaluation_manifest.json', dict(trajectories=manifest,
               frozen_selection_sha256=sha256(OUT/'frozen_selection.json'),
               test_seeds=config['test_seeds'], steps=config['test_steps']))
    plots(summary, traces)
    report(rows, summary, frozen)
    for row in summary:
        if row['pattern'] == 'all':
            print(row, flush=True)


if __name__ == '__main__':
    cv2.setNumThreads(1)
    main()

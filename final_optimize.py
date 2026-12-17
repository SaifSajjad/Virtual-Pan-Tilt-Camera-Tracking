"""Small validation-only policy study and a single fresh, saved-path test."""
import csv
import json
import hashlib
import cv2
import numpy as np
from common import ROOT, SEEDS, write_csv, write_json, summarize, model_path, pyplot
from environment import TrackingEnvironment
from agent import QLearningAgent
from improved_agent import ImprovedQLearningAgent
from baseline import ProportionalController
from efficient_policy import EfficientPolicy
from trajectories import save_suite, load_suite

OUT = ROOT/'results'/'final_optimization'
METRICS = ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements', 'cumulative_reward')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def run(controller, path):
    env = TrackingEnvironment(trajectory=path)
    infos, last_direction, reversals = [], [0, 0], 0
    for _ in range(env.steps):
        previous = env.camera.copy()
        _, _, _, info = env.step(controller.act(env.observation))
        delta = env.camera-previous
        for axis in range(2):
            if delta[axis]:
                direction = int(np.sign(delta[axis]))
                reversals += int(last_direction[axis] != 0 and last_direction[axis] != direction)
                last_direction[axis] = direction
        infos.append(info)
    return dict(**summarize(infos), direction_reversals=reversals)


def evaluate_suite(suite, controllers):
    manifest, paths = load_suite(suite)
    rows = []
    for entry in manifest['entries']:
        for name, seed, controller in controllers:
            metrics = run(controller, paths[entry['key']])
            rows.append(dict(controller=name, training_seed=seed, pattern=entry['pattern'],
                             trajectory_seed=entry['seed'], trajectory_sha256=entry['sha256'],
                             steps=entry['steps'], **metrics))
        print('Evaluated', entry['key'], flush=True)
    return rows


def aggregate(rows):
    summary = []
    names = list(dict.fromkeys(r['controller'] for r in rows))
    for pattern in ('slow', 'fast', 'circular', 'random', 'all'):
        for name in names:
            subset = [r for r in rows if r['controller'] == name and
                      (pattern == 'all' or r['pattern'] == pattern)]
            row = dict(pattern=pattern, controller=name, episodes=len(subset))
            for metric in (*METRICS, 'direction_reversals'):
                values = [float(r[metric]) for r in subset]
                row[metric] = float(np.mean(values))
                row[metric+'_std'] = float(np.std(values, ddof=1))
            summary.append(row)
    return summary


def eligible(row, reference, reward_gate=False):
    passed = (row['camera_movements'] <= .9*reference['camera_movements'] and
              row['mean_error_px'] <= reference['mean_error_px']+2 and
              row['success_rate'] >= reference['success_rate']-.01 and
              row['loss_rate'] <= reference['loss_rate']+.002)
    return passed and (not reward_gate or row['cumulative_reward'] >= reference['cumulative_reward']-10)


def study():
    if (OUT/'test_episodes.csv').exists():
        raise RuntimeError('Study already complete; verified results will not be overwritten')
    config_path = ROOT/'submission_protocol.json'
    config = json.loads(config_path.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    agents = {s: ImprovedQLearningAgent.load(ROOT/'models'/'improved'/f'q_seed{s}_alpha0.1.npz') for s in SEEDS}
    controllers = [('Improved RL', s, a) for s, a in agents.items()]
    for margin in config['movement_margins']:
        controllers += [(f'margin_{margin:g}', s, EfficientPolicy(a, margin)) for s, a in agents.items()]
    validation_path = OUT/'validation_trajectories.npz'
    save_suite(validation_path, config['validation_seeds'], config['steps'])
    rows = evaluate_suite(validation_path, controllers)
    write_csv(OUT/'validation_episodes.csv', rows)
    summary = aggregate(rows)
    write_csv(OUT/'validation_summary.csv', summary)
    overall = [r for r in summary if r['pattern'] == 'all']
    reference = next(r for r in overall if r['controller'] == 'Improved RL')
    options = [r for r in overall if r['controller'] != 'Improved RL']
    qualified = [r for r in options if eligible(r, reference)]
    if qualified:
        selected = min(qualified, key=lambda r: (r['camera_movements'], r['mean_error_px']))
    else:
        selected = min(options, key=lambda r: r['mean_error_px']+.03*r['camera_movements']+100*r['loss_rate'])
    margin = float(selected['controller'].split('_')[1])
    frozen = dict(margin=margin, validation_eligible=bool(qualified), validation=selected,
                  protocol_sha256=digest(config_path),
                  model_sha256={str(s): digest(ROOT/'models'/'improved'/f'q_seed{s}_alpha0.1.npz') for s in SEEDS},
                  baseline_sha256=digest(ROOT/'baseline.py'),
                  policy_sha256=digest(ROOT/'efficient_policy.py'),
                  note='Frozen before creating or observing final test paths. No additional training.')
    write_json(OUT/'frozen_selection.json', frozen)
    print('Frozen validation choice:', frozen, flush=True)
    test_path = OUT/'test_trajectories.npz'
    save_suite(test_path, config['test_seeds'], config['steps'])
    test_controllers = [('Baseline', '', ProportionalController())]
    test_controllers += [('Original RL', s, QLearningAgent.load(model_path(s))) for s in SEEDS]
    test_controllers += [('Improved RL', s, a) for s, a in agents.items()]
    test_controllers += [('Efficient RL', s, EfficientPolicy(a, margin)) for s, a in agents.items()]
    rows = evaluate_suite(test_path, test_controllers)
    summary = aggregate(rows)
    write_csv(OUT/'test_episodes.csv', rows)
    write_csv(OUT/'comparison_summary.csv', summary)
    overall = {r['controller']: r for r in summary if r['pattern'] == 'all'}
    promoted = frozen['validation_eligible'] and eligible(overall['Efficient RL'], overall['Improved RL'], True)
    write_json(OUT/'deployment.json', dict(default='Efficient RL' if promoted else 'Improved RL',
               promoted=promoted, margin=margin, frozen_selection_sha256=digest(OUT/'frozen_selection.json'),
               note='Predeclared gate applied once; no post-test tuning. All candidates remain reported.'))
    plots(summary)
    report(summary, frozen, promoted)
    print('FINAL:', list(overall.values()), 'Promoted:', promoted, flush=True)


def plots(summary):
    plt = pyplot()
    names = ('Baseline', 'Original RL', 'Improved RL', 'Efficient RL')
    colors = ('#4d8ff5', '#9daabd', '#28b99e', '#eab464')
    titles = ('Mean tracking error (px)', 'Tracking success (%)', 'Target loss (%)',
              'Camera movements / episode', 'Original reward / episode', 'Direction reversals / episode')
    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    for ax, metric, title in zip(axes.flat, (*METRICS, 'direction_reversals'), titles):
        for i, name in enumerate(names):
            rows = [r for r in summary if r['controller'] == name and r['pattern'] != 'all']
            scale = 100 if 'rate' in metric else 1
            ax.bar(np.arange(4)+(i-1.5)*.2, [r[metric]*scale for r in rows], .19,
                   yerr=[r[metric+'_std']*scale for r in rows], capsize=2,
                   label=name, color=colors[i], error_kw={'linewidth': .8})
        ax.set_xticks(range(4), ['Slow', 'Fast', 'Circular', 'Random'])
        ax.set_title(title)
        if 'rate' in metric:
            ax.set_ylim(bottom=0)
    axes.flat[0].legend(fontsize=8)
    fig.suptitle('Fresh saved test paths | all 3 training seeds | whiskers: episode SD, not CI')
    fig.tight_layout()
    fig.savefig(OUT/'controller_comparison.png', dpi=170)
    plt.close(fig)


def report(summary, frozen, promoted):
    text = '# Final movement-efficiency experiment\n\n'
    text += ('Three existing, independently trained version-2 Q-tables are reused unchanged. '
             'This is a disclosed policy-level movement margin, not new Q-learning training. '
             'Original environment rewards and all original metrics remain unchanged. '
             'Configuration selection uses new validation paths; the final test uses fresh stored paths.\n\n')
    text += f"Selected margin: {frozen['margin']:g}. Validation eligible: {frozen['validation_eligible']}. "
    text += f"Default after the predeclared final gate: **{'Efficient RL' if promoted else 'Improved RL'}**.\n\n"
    text += '| Pattern | Controller | Error px | Success % | Loss % | Moves | Original reward | Reversals |\n'
    text += '|---|---|---:|---:|---:|---:|---:|---:|\n'
    for r in summary:
        text += (f"| {r['pattern']} | {r['controller']} | {r['mean_error_px']:.2f} | "
                 f"{100*r['success_rate']:.2f} | {100*r['loss_rate']:.3f} | "
                 f"{r['camera_movements']:.2f} | {r['cumulative_reward']:.2f} | {r['direction_reversals']:.2f} |\n")
    text += ('\nAll controllers replay the same 48 saved trajectories, 480 steps each. '
             'Baseline: 48 episodes; each RL version: 144 episodes from all three training seeds. '
             'Standard deviations are in the CSV/graphs; shared paths mean these are not confidence intervals. '
             'Reversals count sign changes between successive nonzero moves on each axis, including legitimate '
             'target turns; stays do not reset direction memory. This diagnostic does not replace any original metric.\n\n'
             'Historical version-2 figures (69.28 px, 40.03% success, 0.064% loss) use a different test set; '
             'compare controller versions within the new paired table, not across unrelated test samples. '
             'No claim of cross-platform bitwise regeneration is made: saved coordinates are the replay reference.\n')
    (OUT/'RESULTS.md').write_text(text, encoding='utf-8')


if __name__ == '__main__':
    cv2.setNumThreads(1)
    study()

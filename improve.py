"""Validation-only selection and independent retraining for the improved agent.

Run --stage pilots, then --stage train, then improved_evaluate.py once.
No function in this file generates or evaluates a final test trajectory.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import cv2
import numpy as np
from common import ROOT, SEEDS, write_csv, write_json, summarize, pyplot
from environment import TrackingEnvironment, PATTERNS, make_trajectory
from improved_agent import ImprovedQLearningAgent, learning_reward
from evaluate import run_episode

OUT = ROOT/'results'/'improved'
MODELS = ROOT/'models'/'improved'
PROTOCOL_PATH = ROOT/'improvement_protocol.json'


def protocol():
    return json.loads(PROTOCOL_PATH.read_text(encoding='utf-8'))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def epsilon_at(episode, budget):
    if episode >= .8*budget:
        return .01
    return max(.01, .35*np.exp(-episode/(.2*budget)))


def validation(agent, label, seed, checkpoint=0):
    config = protocol()
    rows = []
    for pattern in PATTERNS:
        for trajectory_seed in config['validation_seeds']:
            path = make_trajectory(pattern, trajectory_seed, config['validation_steps'])
            metrics, _ = run_episode(agent, path)
            rows.append(dict(candidate=label, training_seed=seed, checkpoint=checkpoint,
                             pattern=pattern, trajectory_seed=trajectory_seed,
                             trajectory_sha256=hashlib.sha256(path.tobytes()).hexdigest(), **metrics))
    means = {name: float(np.mean([r[name] for r in rows])) for name in
             ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements', 'cumulative_reward')}
    return means, rows


def train(seed, candidate, episodes, steps, directory, checkpoints=()):
    config = protocol()
    agent = ImprovedQLearningAgent(alpha=config['alpha'], gamma=config['gamma'], seed=seed,
                                  lead=candidate['lead'], reachable=candidate['reachable'])
    rng = np.random.default_rng(seed+10000)
    logs, validations = [], []
    started = time.perf_counter()
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for episode in range(episodes):
        path_seed = int(rng.integers(0, 900000))
        pattern = PATTERNS[episode % 4]
        env = TrackingEnvironment(pattern, path_seed, steps)
        obs = env.observation
        epsilon = epsilon_at(episode, episodes)
        infos, shaped_total = [], 0.
        for _ in range(steps):
            action = agent.act(obs, epsilon)
            next_obs, base, done, info = env.step(action)
            shaped = learning_reward(base, obs, next_obs, done, agent.gamma, candidate['shaping'])
            agent.update(obs, action, shaped, next_obs, done)
            shaped_total += shaped
            infos.append(info)
            obs = next_obs
        logs.append(dict(episode=episode+1, seed=seed, alpha=agent.alpha,
                         trajectory_seed=path_seed, pattern=pattern, epsilon=epsilon,
                         learning_return=shaped_total, **summarize(infos)))
        if (episode+1) % 100 == 0:
            print(f"{candidate['name']} seed={seed} episode={episode+1}/{episodes}", flush=True)
        if episode+1 in checkpoints or episode+1 == episodes:
            metadata = dict(candidate=candidate, seed=seed, alpha=agent.alpha, gamma=agent.gamma,
                            episodes=episode+1, total_schedule_episodes=episodes, steps=steps,
                            visited_states=int(np.count_nonzero(agent.visits.sum(axis=1))),
                            transitions=int(agent.visits.sum()),
                            elapsed_seconds=time.perf_counter()-started,
                            protocol_sha256=sha256(PROTOCOL_PATH))
            agent.save(directory/f'q_seed{seed}_ep{episode+1}.npz', metadata)
            write_csv(directory/f'train_seed{seed}.csv', logs)
            write_json(directory/f'train_seed{seed}.json', metadata)
            if episode+1 in checkpoints:
                means, rows = validation(agent, candidate['name'], seed, episode+1)
                validations.extend(rows)
                print(f'  Validation checkpoint {episode+1}: {means}', flush=True)
    return agent, logs, validations


def select(rows):
    return min(rows, key=lambda r: (r['mean_error_px'], -r['success_rate'], r['loss_rate']))


def pilots():
    config = protocol()
    if (OUT/'selection.json').exists():
        raise RuntimeError('Pilot selection already exists; refusing to overwrite an experiment')
    summaries, raw = [], []
    # Also measure the unchanged original agent on VALIDATION, not the old test set.
    from agent import QLearningAgent
    from baseline import ProportionalController
    from common import model_path
    for label, controller in [('Baseline', ProportionalController()),
                              ('Original RL seed 42', QLearningAgent.load(model_path(42)))]:
        means, rows = validation(controller, label, 42)
        summaries.append(dict(candidate=label, **means))
        raw.extend(rows)
    for candidate in config['candidates']:
        directory = MODELS/'pilots'/candidate['name']
        agent, logs, _ = train(config['pilot_training_seed'], candidate,
                               config['pilot_episodes'], config['pilot_steps'], directory)
        means, rows = validation(agent, candidate['name'], config['pilot_training_seed'])
        summaries.append(dict(candidate=candidate['name'], **means))
        raw.extend(rows)
        write_csv(OUT/f"pilot_{candidate['name']}_training.csv", logs)
        print('Pilot validation:', summaries[-1], flush=True)
        write_csv(OUT/'pilot_summary.csv', summaries)
        write_csv(OUT/'pilot_validation_episodes.csv', raw)
    names = {c['name'] for c in config['candidates']}
    winner = select([r for r in summaries if r['candidate'] in names])
    chosen = next(c for c in config['candidates'] if c['name'] == winner['candidate'])
    write_json(OUT/'selection.json', dict(candidate=chosen, validation=winner,
               protocol_sha256=sha256(PROTOCOL_PATH), test_evaluated=False))
    print('Selected using validation only:', chosen, flush=True)


def final_seed(seed, candidate, budget, steps, checkpoints):
    """A separate process owns each RNG/Q-table; no information is shared."""
    cv2.setNumThreads(1)
    _, logs, rows = train(seed, candidate, budget, steps, MODELS/'checkpoints', checkpoints)
    return seed, logs, rows


def final_training(workers=3):
    config = protocol()
    if (OUT/'frozen_selection.json').exists():
        raise RuntimeError('Final models are already frozen; refusing to change them')
    choice = json.loads((OUT/'selection.json').read_text())
    candidate = choice['candidate']
    raw, curves = [], []
    checkpoints = config['final_checkpoints']
    from concurrent.futures import ProcessPoolExecutor, as_completed
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(final_seed, seed, candidate, max(checkpoints),
                               config['final_steps'], checkpoints) for seed in SEEDS]
        for future in as_completed(futures):
            seed, logs, rows = future.result()
            curves.append((seed, logs))
            raw.extend(rows)
            write_csv(OUT/f'train_seed{seed}.csv', logs)
            write_csv(OUT/'checkpoint_validation_episodes.csv', raw)
    curves.sort(key=lambda item: item[0])
    summaries = []
    for checkpoint in checkpoints:
        selected = [r for r in raw if r['checkpoint'] == checkpoint]
        summaries.append(dict(checkpoint=checkpoint, **{
            m: float(np.mean([r[m] for r in selected])) for m in
            ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements', 'cumulative_reward')}))
    write_csv(OUT/'duration_validation_summary.csv', summaries)
    chosen = select(summaries)
    import shutil
    hashes = {}
    for seed in SEEDS:
        source = MODELS/'checkpoints'/f"q_seed{seed}_ep{chosen['checkpoint']}.npz"
        target = MODELS/f'q_seed{seed}_alpha0.1.npz'
        shutil.copy2(source, target)
        hashes[str(seed)] = sha256(target)
    frozen = dict(candidate=candidate, checkpoint=chosen['checkpoint'], alpha=.1,
                  gamma=config['gamma'], training_steps=config['final_steps'],
                  validation_summary=chosen, model_sha256=hashes,
                  protocol_sha256=sha256(PROTOCOL_PATH),
                  baseline_sha256=sha256(ROOT/'baseline.py'),
                  test_evaluated=False,
                  note='Selected solely on validation; committed before final test evaluation.')
    write_json(OUT/'frozen_selection.json', frozen)
    plot_training(curves, chosen['checkpoint'])
    print('Frozen selection:', frozen, flush=True)


def plot_training(curves, selected):
    plt = pyplot()
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    for seed, logs in curves:
        for ax, metric in zip(axes, ('cumulative_reward', 'mean_error_px', 'learning_return')):
            values = [r[metric] for r in logs]
            smooth = np.convolve(values, np.ones(40)/40, mode='valid')
            ax.plot(np.arange(40, len(values)+1), smooth, label=f'seed {seed}')
            ax.axvline(selected, color='gray', linestyle='--', alpha=.4)
            ax.set_xlabel('Training episode')
    for ax, title in zip(axes, ('Unchanged benchmark return', 'Tracking error (px)', 'Training return')):
        ax.set_title(title+' | 40-episode mean')
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(OUT/'learning_curves.png', dpi=170)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('pilots', 'train'), required=True)
    parser.add_argument('--workers', type=int, default=3, choices=(1, 2, 3),
                        help='Independent processes for final training seeds')
    args = parser.parse_args()
    cv2.setNumThreads(1)
    OUT.mkdir(parents=True, exist_ok=True)
    if args.stage == 'pilots':
        pilots()
    else:
        final_training(args.workers)

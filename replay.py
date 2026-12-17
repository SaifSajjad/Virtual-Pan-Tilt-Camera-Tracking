"""Replay saved final trajectories and check their previously measured scores."""
import argparse
import cv2
import numpy as np
from common import ROOT, SEEDS, model_path, write_json
from agent import QLearningAgent
from improved_agent import ImprovedQLearningAgent
from efficient_policy import EfficientPolicy
from baseline import ProportionalController
from trajectories import load_suite
from final_optimize import OUT, run, read_rows, METRICS


def controller(name, seed):
    if name == 'Baseline':
        return ProportionalController()
    if name == 'Original RL':
        return QLearningAgent.load(model_path(seed))
    agent = ImprovedQLearningAgent.load(ROOT/'models'/'improved'/f'q_seed{seed}_alpha0.1.npz')
    if name == 'Improved RL':
        return agent
    import json
    config = json.loads((OUT/'deployment.json').read_text())
    return EfficientPolicy(agent, config['margin'])


def verify_sample():
    manifest, paths = load_suite(OUT/'test_trajectories.npz')
    first_seed = min(e['seed'] for e in manifest['entries'])
    rows = [r for r in read_rows(OUT/'test_episodes.csv') if int(r['trajectory_seed']) == first_seed]
    for row in rows:
        seed = int(row['training_seed']) if row['training_seed'] else 42
        metrics = run(controller(row['controller'], seed), paths[f"{row['pattern']}_{first_seed}"])
        for metric in (*METRICS, 'direction_reversals'):
            if not np.isclose(metrics[metric], float(row[metric]), rtol=1e-10, atol=1e-8):
                raise AssertionError(f"Replay differs: {row['controller']} {row['pattern']} {metric}")
    result = dict(passed=True, controller_episodes=len(rows), trajectory_seed=first_seed,
                  note='All four patterns, all controller versions and all training seeds; saved coordinates only.')
    write_json(ROOT/'results'/'submission_qa'/'replay_check.json', result)
    print(result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-sample', action='store_true')
    parser.add_argument('--controller', choices=('Baseline', 'Original RL', 'Improved RL', 'Efficient RL'), default='Improved RL')
    parser.add_argument('--seed', choices=SEEDS, type=int, default=42)
    parser.add_argument('--pattern', choices=('slow', 'fast', 'circular', 'random'), default='slow')
    parser.add_argument('--trajectory-seed', type=int, default=4000000)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    if args.verify_sample:
        verify_sample()
    else:
        _, paths = load_suite(OUT/'test_trajectories.npz')
        key = f'{args.pattern}_{args.trajectory_seed}'
        if key not in paths:
            parser.error('That trajectory is not in the saved test artifact')
        print(run(controller(args.controller, args.seed), paths[key]))

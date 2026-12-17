"""Audit generated artifacts for pairing, seed separation, and complete budgets."""
import csv
import json
import hashlib
import platform
import sys
import cv2
import numpy as np
from common import ALPHAS, SEEDS, RESULTS, model_path, write_json
from environment import PATTERNS
from evaluate import EVAL_SEEDS


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def main():
    config = json.loads((RESULTS/'experiment_config.json').read_text())
    model_hashes = []
    schedules = {}
    for alpha in ALPHAS:
        for seed in SEEDS:
            rows = read_csv(RESULTS/f'train_seed{seed}_alpha{alpha:g}.csv')
            assert len(rows) == config['episodes']
            assert all(int(r['trajectory_seed']) < 900000 for r in rows)
            schedules[alpha, seed] = [(r['pattern'], r['trajectory_seed'], r['epsilon']) for r in rows]
            with np.load(model_path(seed, alpha), allow_pickle=False) as data:
                assert data['visits'].sum() == config['episodes']*config['steps']
                assert np.isfinite(data['q']).all()
                model_hashes.append(hashlib.sha256(data['q'].tobytes()).hexdigest())
        if alpha != .01:
            for seed in SEEDS:
                assert schedules[alpha, seed] == schedules[.01, seed]
    assert len(set(model_hashes)) == 9, 'Independent trained tables must differ'
    rows = read_csv(RESULTS/'evaluation_episodes.csv')
    assert len(rows) == len(PATTERNS)*len(EVAL_SEEDS)*4
    for pattern in PATTERNS:
        for seed in EVAL_SEEDS:
            paired = [r for r in rows if r['pattern'] == pattern and int(r['trajectory_seed']) == seed]
            assert len(paired) == 4
            assert len({r['trajectory_sha256'] for r in paired}) == 1
            assert sum(r['controller'] == 'Baseline' for r in paired) == 1
            assert {int(r['training_seed']) for r in paired if r['controller'] == 'RL'} == set(SEEDS)
    alpha_rows = read_csv(RESULTS/'alpha_evaluation_episodes.csv')
    assert len(alpha_rows) == 3*3*4*len(EVAL_SEEDS)
    for row in rows+alpha_rows:
        assert 0 <= float(row['success_rate']) <= 1
        assert 0 <= float(row['loss_rate']) <= 1
        assert float(row['success_rate'])+float(row['loss_rate']) <= 1+1e-12
    result = dict(passed=True, models=9, main_evaluation_episodes=len(rows),
                  alpha_evaluation_episodes=len(alpha_rows),
                  training_transitions=9*config['episodes']*config['steps'],
                  checks=['finite independent Q-tables', 'complete training budgets',
                          'matched alpha training schedules', 'disjoint test seeds',
                          'identical paired trajectory hashes', 'valid metric rates'])
    result['runtime'] = dict(python=sys.version, platform=platform.platform(),
                             numpy=np.__version__, opencv=cv2.__version__)
    write_json(RESULTS/'validation.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()

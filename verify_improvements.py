"""Audit preservation, physical equivalence, frozen selection and fair evaluation."""
import csv
import hashlib
import json
import sys
import types
from pathlib import Path
import cv2
import numpy as np
from common import ROOT, SEEDS, write_json
from environment import TrackingEnvironment, PATTERNS, ACTION_DELTAS, make_trajectory
from improve import OUT, MODELS, protocol, sha256, PROTOCOL_PATH
from improved_agent import ImprovedQLearningAgent
from improved_evaluate import aggregate


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def verify_preservation():
    archive = ROOT/'archive'/'original_v1'
    manifest = json.loads((archive/'sha256_manifest.json').read_text())
    for relative, expected in manifest.items():
        assert sha256(archive/relative) == expected, f'Archive changed: {relative}'
        # Preserve every historical output also in its original root location.
        if Path(relative).parts[0] in ('models', 'results'):
            assert sha256(ROOT/relative) == expected, f'Original artifact changed: {relative}'
    assert sha256(ROOT/'baseline.py') == sha256(archive/'baseline.py')
    # Execute archived source without creating or modifying archive bytecode files.
    original = types.ModuleType('original_environment_audit')
    sys.modules[original.__name__] = original
    exec(compile((archive/'environment.py').read_text(encoding='utf-8'),
                 str(archive/'environment.py'), 'exec'), original.__dict__)
    np.testing.assert_array_equal(ACTION_DELTAS, original.ACTION_DELTAS)
    for pattern in PATTERNS:
        path = make_trajectory(pattern, 777, 120)
        np.testing.assert_array_equal(path, original.make_trajectory(pattern, 777, 120))
        old, new = original.TrackingEnvironment(trajectory=path), TrackingEnvironment(trajectory=path)
        rng = np.random.default_rng(789)
        for _ in range(120):
            action = int(rng.integers(5))
            old_obs, old_reward, old_done, old_info = old.step(action)
            new_obs, new_reward, new_done, new_info = new.step(action)
            np.testing.assert_array_equal(old.camera, new.camera)
            np.testing.assert_array_equal(old.frame(), new.frame())
            np.testing.assert_array_equal(old_obs.error, new_obs.error)
            np.testing.assert_array_equal(old_obs.motion, new_obs.motion)
            assert old_obs.detected == new_obs.detected
            assert (old_reward, old_done, old_info) == (new_reward, new_done, new_info)
    return len(manifest)


def main():
    preserved = verify_preservation()
    config = protocol()
    frozen = json.loads((OUT/'frozen_selection.json').read_text())
    assert frozen['protocol_sha256'] == sha256(PROTOCOL_PATH)
    assert frozen['baseline_sha256'] == sha256(ROOT/'baseline.py')
    started = json.loads((OUT/'test_started.json').read_text())
    assert started['frozen_selection_sha256'] == sha256(OUT/'frozen_selection.json')
    assert set(config['validation_seeds']).isdisjoint(config['test_seeds'])
    assert min(config['validation_seeds']) > 900000 and min(config['test_seeds']) > 900000
    assert set(config['test_seeds']).isdisjoint(range(1000000, 1000012))
    hashes, schedules, q_hashes = [], [], []
    for seed in SEEDS:
        path = MODELS/f'q_seed{seed}_alpha0.1.npz'
        assert sha256(path) == frozen['model_sha256'][str(seed)]
        hashes.append(sha256(path))
        agent = ImprovedQLearningAgent.load(path)
        q_hashes.append(hashlib.sha256(agent.q.tobytes()).hexdigest())
        assert agent.alpha == .1
        assert agent.visits.sum() == frozen['checkpoint']*config['final_steps']
        assert np.isfinite(agent.q).all()
        logs = read_csv(MODELS/'checkpoints'/f'train_seed{seed}.csv')
        assert len(logs) == max(config['final_checkpoints'])
        assert all(int(r['trajectory_seed']) < 900000 for r in logs)
        schedules.append([r['trajectory_seed'] for r in logs])
    assert len(set(hashes)) == 3
    assert len(set(q_hashes)) == 3
    assert len({tuple(s) for s in schedules}) == 3
    rows = read_csv(OUT/'evaluation_episodes.csv')
    expected_paths = len(config['test_seeds'])*4
    assert len(rows) == expected_paths*7
    for pattern in PATTERNS:
        for seed in config['test_seeds']:
            paired = [r for r in rows if r['pattern'] == pattern and int(r['trajectory_seed']) == seed]
            assert len(paired) == 7
            digest = hashlib.sha256(make_trajectory(pattern, seed, config['test_steps']).tobytes()).hexdigest()
            assert {r['trajectory_sha256'] for r in paired} == {digest}
            assert {int(r['steps']) for r in paired} == {config['test_steps']}
            assert sum(r['controller'] == 'Baseline' for r in paired) == 1
            for name in ('Original RL', 'Improved RL'):
                assert {int(r['training_seed']) for r in paired if r['controller'] == name} == set(SEEDS)
    for r in rows:
        assert 0 <= float(r['success_rate']) <= 1
        assert 0 <= float(r['loss_rate']) <= 1
        assert float(r['success_rate'])+float(r['loss_rate']) <= 1+1e-12
    # Check that the published summary is derived from all raw rows without filtering.
    numeric = []
    for r in rows:
        numeric.append({k: float(v) if k in ('mean_error_px', 'success_rate', 'loss_rate',
                        'camera_movements', 'cumulative_reward', 'geometric_floor_px') else v
                        for k, v in r.items()})
    recalculated = aggregate(numeric)
    published = read_csv(OUT/'comparison_summary.csv')
    assert len(published) == len(recalculated) == 15
    for actual, saved in zip(recalculated, published):
        assert actual['controller'] == saved['controller'] and actual['pattern'] == saved['pattern']
        for name, value in actual.items():
            if isinstance(value, (int, float)):
                assert np.isclose(value, float(saved[name]))
    ui = json.loads((OUT/'ui_test.json').read_text())
    assert ui['passed'] and ui['edition'] == 'improved'
    result = dict(passed=True, preserved_archive_files=preserved, final_models=3,
                  final_test_paths=expected_paths, final_test_controller_episodes=len(rows),
                  selected_checkpoint=frozen['checkpoint'],
                  selected_transitions_per_agent=frozen['checkpoint']*config['final_steps'],
                  checks=['original archive hashes intact', 'original models/results untouched',
                          'baseline byte-identical', 'pixel/action/reward/trajectory equivalence',
                          'disjoint training/validation/new-test splits',
                          'frozen model/protocol hashes', 'independent finite Q-tables',
                          'all controllers paired on identical final paths',
                          'summary reconstructed from all raw metrics',
                          'Pygame self-test uses the improved policy'],
                  runtime=dict(python=sys.version, numpy=np.__version__, opencv=cv2.__version__))
    write_json(OUT/'validation.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    cv2.setNumThreads(1)
    main()

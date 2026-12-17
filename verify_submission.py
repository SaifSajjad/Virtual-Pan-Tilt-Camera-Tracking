"""Portable release audit. Does not overwrite historical evaluation outputs."""
import hashlib
import json
from pathlib import Path
import numpy as np
from common import ROOT, SEEDS, model_path, write_json
from improved_agent import ImprovedQLearningAgent
from agent import QLearningAgent
from trajectories import load_suite
from final_optimize import OUT, aggregate, read_rows, digest, eligible
from ui_data import load_controllers


def check_backups():
    """Archives stay outside the clean ZIP; audit them when in the working tree."""
    dest = ROOT/'archive'/'pre_submission_v2'
    if not dest.exists():
        return dict(available=False, note='Clean package excludes backups; working-tree audit is recorded separately.')
    manifest = json.loads((dest/'sha256_manifest.json').read_text())
    preserved = 0
    for relative, expected in manifest.items():
        if digest(dest/relative) != expected:
            raise AssertionError('Backup changed: '+relative)
        if Path(relative).parts[0] in ('models', 'results'):
            if digest(ROOT/relative) != expected:
                raise AssertionError('Verified historical output changed: '+relative)
            preserved += 1
    return dict(available=True, backup_files=len(manifest), preserved_historical_artifacts=preserved)


def main():
    backups = check_backups()
    frozen = json.loads((OUT/'frozen_selection.json').read_text())
    deployment = json.loads((OUT/'deployment.json').read_text())
    assert digest(ROOT/'submission_protocol.json') == frozen['protocol_sha256']
    assert digest(ROOT/'baseline.py') == frozen['baseline_sha256']
    assert digest(ROOT/'efficient_policy.py') == frozen['policy_sha256']
    assert digest(OUT/'frozen_selection.json') == deployment['frozen_selection_sha256']
    q_hashes = []
    for seed in SEEDS:
        path = ROOT/'models'/'improved'/f'q_seed{seed}_alpha0.1.npz'
        assert digest(path) == frozen['model_sha256'][str(seed)]
        agent = ImprovedQLearningAgent.load(path)
        assert agent.visits.sum() == 1200*360 and agent.alpha == .1
        q_hashes.append(hashlib.sha256(agent.q.tobytes()).hexdigest())
        for alpha in (.01, .1, .5):
            QLearningAgent.load(model_path(seed, alpha))
    assert len(set(q_hashes)) == 3
    val, validation_paths = load_suite(OUT/'validation_trajectories.npz')
    test, test_paths = load_suite(OUT/'test_trajectories.npz')
    assert {e['seed'] for e in val['entries']}.isdisjoint({e['seed'] for e in test['entries']})
    rows = read_rows(OUT/'test_episodes.csv')
    assert len(rows) == 48*10 and len(test_paths) == 48 and len(validation_paths) == 16
    for entry in test['entries']:
        paired = [r for r in rows if r['pattern'] == entry['pattern'] and int(r['trajectory_seed']) == entry['seed']]
        assert len(paired) == 10
        assert {r['trajectory_sha256'] for r in paired} == {entry['sha256']}
        for name in ('Original RL', 'Improved RL', 'Efficient RL'):
            assert {int(r['training_seed']) for r in paired if r['controller'] == name} == set(SEEDS)
        assert sum(r['controller'] == 'Baseline' for r in paired) == 1
    recalculated = aggregate(rows)
    saved = read_rows(OUT/'comparison_summary.csv')
    assert len(recalculated) == len(saved) == 20
    for computed, reported in zip(recalculated, saved):
        assert computed['controller'] == reported['controller'] and computed['pattern'] == reported['pattern']
        for name, value in computed.items():
            if isinstance(value, (float, int)):
                assert np.isclose(value, float(reported[name]))
    all_rows = {r['controller']: r for r in recalculated if r['pattern'] == 'all'}
    promoted = frozen['validation_eligible'] and eligible(all_rows['Efficient RL'], all_rows['Improved RL'], True)
    assert promoted == deployment['promoted']
    _, errors, default = load_controllers()
    assert not errors and default == deployment['default']
    qa = ROOT/'results'/'submission_qa'
    assert json.loads((qa/'ui_test.json').read_text())['passed']
    assert json.loads((qa/'replay_check.json').read_text())['passed']
    report = dict(passed=True, backup_audit=backups, independent_models=3,
                  original_alpha_models_loadable=9, final_paths=48, controller_episodes=480,
                  deployment=deployment['default'], policy_trial_promoted=promoted,
                  checks=['historical results preserved when archives available', 'baseline hash unchanged',
                          'frozen model/policy/protocol hashes', 'all test paths saved and paired',
                          'all 3 training seeds retained', 'summary reconstructed from every raw row',
                          'predeclared default selection gate', 'UI and saved-path replay tests passed'])
    write_json(qa/'submission_audit.json', report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

"""Verify a display-only Step 1 against its backup without retraining policies."""
import hashlib
import json
import types
from unittest.mock import patch
import cv2
import numpy as np
from common import ROOT, summarize, write_json
from environment import TrackingEnvironment, PATTERNS
from ui_data import load_controllers
from precision import PRECISION_OPTIONS, precision_rate
import vision

BACKUP = ROOT/'archive'/'step1_before_precision'
OUT = ROOT/'results'/'precision_step1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preservation():
    manifest = json.loads((BACKUP/'sha256_manifest.json').read_text())
    preserved_outputs = 0
    for relative, expected in manifest.items():
        assert sha(BACKUP/relative) == expected, f'Backup changed: {relative}'
        if relative.startswith(('models/', 'results/')):
            assert sha(ROOT/relative) == expected, f'Historical output changed: {relative}'
            preserved_outputs += 1
    unchanged_source = ('environment.py', 'baseline.py', 'agent.py', 'improved_agent.py',
                        'efficient_policy.py', 'ui_data.py', 'train.py', 'improve.py')
    for name in unchanged_source:
        assert sha(ROOT/name) == sha(BACKUP/name), f'Unexpected out-of-scope change: {name}'
    return dict(backup_files=len(manifest), unchanged_model_and_result_files=preserved_outputs,
                unchanged_control_and_training_source=list(unchanged_source))


def rollout(mode, pattern, detector):
    controllers, errors, _ = load_controllers()
    assert not errors
    env = TrackingEnvironment(pattern, 900001, steps=360)
    controller = controllers[mode]
    records, observations = [], []
    with patch.object(vision, 'detect_ball', detector):
        env.reset()
        for _ in range(env.steps):
            obs = env.observation
            observations.append((obs.detected, *obs.error, *obs.motion))
            action = controller.act(obs)
            _, _, _, info = env.step(action)
            records.append(dict(action=action, camera_x=int(env.camera[0]), camera_y=int(env.camera[1]), **info))
    return records, observations


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    preserved = preservation()
    original = types.ModuleType('step1_original_vision')
    exec(compile((BACKUP/'vision.py').read_text(encoding='utf-8'), str(BACKUP/'vision.py'), 'exec'), original.__dict__)
    cases = []
    modes = list(load_controllers()[0])
    detector = vision.detect_ball
    for mode in modes:
        for pattern in PATTERNS:
            before, before_obs = rollout(mode, pattern, original.detect_ball)
            after, after_obs = rollout(mode, pattern, detector)
            assert before == after, f'Actions or historical metrics changed: {mode}, {pattern}'
            assert before_obs == after_obs, f'Controller observations changed: {mode}, {pattern}'
            historical = summarize(after)['success_rate']
            assert precision_rate(after, 40) == historical
            cases.append(dict(mode=mode, pattern=pattern, steps=len(after), identical_before_after=True))
    ui = json.loads((OUT/'ui_test.json').read_text())
    assert ui['passed'] and ui['precision_options_tested'] == list(PRECISION_OPTIONS)
    assert ui['historical_success_radius'] == 40
    # Re-check hashes after the test to detect accidental writes to any Q-table.
    preservation()
    report = dict(passed=True, preservation=preserved, cases=cases,
                  controller_pattern_pairs=len(cases),
                  camera_dimensions=[400, 300], historical_tolerance_px=40,
                  default_precision_px=20, precision_options_px=list(PRECISION_OPTIONS),
                  observations_actions_and_historical_metrics_unchanged=True,
                  training_performed=False,
                  note='Regression rollouts on the demo seed, not a new held-out optimization experiment.')
    write_json(OUT/'step1_audit.json', report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    cv2.setNumThreads(1)
    main()

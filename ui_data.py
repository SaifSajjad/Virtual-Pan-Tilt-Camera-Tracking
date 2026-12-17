"""Controller loading and strict reading of measured results for the UI."""
import csv
import json
from pathlib import Path
import numpy as np
from common import ROOT, model_path
from agent import QLearningAgent
from improved_agent import ImprovedQLearningAgent
from efficient_policy import EfficientPolicy
from baseline import ProportionalController

METRICS = ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements', 'cumulative_reward')
SOURCES = {'Fresh test': ROOT/'results'/'final_optimization'/'comparison_summary.csv',
           'Verified V2': ROOT/'results'/'improved'/'comparison_summary.csv',
           'Original study': ROOT/'results'/'comparison_summary.csv'}


def read_results(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError('Results file contains no measured rows')
    for row in rows:
        if not row.get('controller') or not row.get('pattern'):
            raise ValueError('Results require controller and pattern columns')
        for metric in METRICS:
            row[metric] = float(row[metric])
            row[metric+'_std'] = float(row[metric+'_std'])
            if not np.isfinite(row[metric]) or not np.isfinite(row[metric+'_std']):
                raise ValueError('Results contain non-finite metrics')
        if not 0 <= row['success_rate'] <= 1 or not 0 <= row['loss_rate'] <= 1:
            raise ValueError('Results contain invalid rates')
    return rows


def load_controllers():
    controllers, errors = {'Baseline': ProportionalController()}, {}
    for name, loader, path in (
        ('Original RL', QLearningAgent, model_path(42)),
        ('Improved RL', ImprovedQLearningAgent, ROOT/'models'/'improved'/'q_seed42_alpha0.1.npz')):
        try:
            controllers[name] = loader.load(path)
        except (OSError, ValueError, KeyError, EOFError) as error:
            errors[name] = f'{name} unavailable: {type(error).__name__}. Check model files.'
    default = 'Improved RL' if 'Improved RL' in controllers else 'Baseline'
    deployment = ROOT/'results'/'final_optimization'/'deployment.json'
    try:
        if deployment.exists() and 'Improved RL' in controllers:
            config = json.loads(deployment.read_text(encoding='utf-8'))
            controllers['Efficient RL'] = EfficientPolicy(controllers['Improved RL'], config['margin'])
            if config.get('promoted'):
                default = 'Efficient RL'
    except (OSError, ValueError, KeyError, TypeError) as error:
        errors['Efficient RL'] = f'Efficiency experiment unavailable: {type(error).__name__}'
    return controllers, errors, default

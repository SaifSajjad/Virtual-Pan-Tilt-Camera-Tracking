"""Shared paths, metrics, and plotting helpers for reproducible experiments."""
from pathlib import Path
import csv
import json
import numpy as np

ROOT = Path(__file__).resolve().parent
MODELS = ROOT/'models'
RESULTS = ROOT/'results'
SEEDS = (42, 123, 456)
ALPHAS = (.01, .1, .5)


def model_path(seed, alpha=.1):
    return MODELS/f'q_seed{seed}_alpha{alpha:g}.npz'


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2), encoding='utf-8')


def summarize(infos):
    return dict(mean_error_px=float(np.mean([i['error_px'] for i in infos])),
                success_rate=float(np.mean([i['success'] for i in infos])),
                loss_rate=float(np.mean([i['lost'] for i in infos])),
                camera_movements=int(sum(i['movements'] for i in infos)),
                movement_commands=int(sum(i['move_commands'] for i in infos)),
                cumulative_reward=float(sum(i['reward'] for i in infos)))


def pyplot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.style.use('seaborn-v0_8-whitegrid')
    return plt

"""Read-only presentation adapter. Missing measurements remain None / N/A."""
import csv
import json
import numpy as np
from common import ROOT
from ui_data import SOURCES

METRICS = ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements', 'cumulative_reward')


def number(value):
    try:
        converted = float(value)
        return converted if np.isfinite(converted) else None
    except (TypeError, ValueError):
        return None


class RecordedData:
    def __init__(self):
        self.source = 'Fresh test'
        self.pattern = 'all'
        self.training_source = 'Improved RL'
        self.error, self.rows, self.training_error = '', [], ''
        self.training = {}
        self.reload()
        self.load_training()

    def reload(self):
        try:
            with SOURCES[self.source].open(newline='', encoding='utf-8-sig') as stream:
                raw = list(csv.DictReader(stream))
            self.rows = []
            for record in raw:
                if not record.get('controller') or not record.get('pattern'):
                    raise ValueError('Invalid result labels')
                row = dict(record)
                for key in (*METRICS, *(m+'_std' for m in METRICS), 'episodes'):
                    row[key] = number(record.get(key))
                # Historical aggregate files do not contain a precision score.
                row['precision_rate'] = number(record.get('precision_rate'))
                for key in ('success_rate','loss_rate','precision_rate'):
                    if row[key] is not None and not 0 <= row[key] <= 1:
                        row[key] = None
                self.rows.append(row)
            if not self.rows:
                raise ValueError('No saved measurements')
            self.error = ''
        except (OSError, ValueError, csv.Error, KeyError) as error:
            self.rows, self.error = [], f'Recorded data unavailable: {error}'

    def selected(self):
        return [r for r in self.rows if r['pattern'] == self.pattern]

    def load_training(self):
        self.training, self.training_error = {}, ''
        try:
            for seed in (42, 123, 456):
                path = (ROOT/'results'/'improved'/f'train_seed{seed}.csv' if self.training_source == 'Improved RL'
                        else ROOT/'results'/f'train_seed{seed}_alpha0.1.csv')
                with path.open(newline='', encoding='utf-8-sig') as stream:
                    self.training[seed] = [{k: number(v) for k, v in row.items()}
                                           for row in csv.DictReader(stream)]
        except (OSError, ValueError, csv.Error) as error:
            self.training, self.training_error = {}, f'Training logs unavailable: {error}'

    def configuration(self):
        try:
            path = (ROOT/'results'/'improved'/'frozen_selection.json' if self.training_source == 'Improved RL'
                    else ROOT/'results'/'train_seed42_alpha0.1.json')
            return json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return {}

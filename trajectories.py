"""Portable, immutable trajectory artifacts for exact replay across machines."""
from pathlib import Path
import hashlib
import json
import numpy as np
from environment import make_trajectory, PATTERNS


def canonical_hash(points):
    """Hash values in explicit little-endian float64, C order (not NPZ bytes)."""
    array = np.ascontiguousarray(points, dtype='<f8')
    if array.ndim != 2 or array.shape[1] != 2 or not np.isfinite(array).all():
        raise ValueError('Expected finite trajectory with shape (steps+1, 2)')
    header = json.dumps({'shape': list(array.shape), 'dtype': '<f8'}, sort_keys=True).encode('ascii')
    return hashlib.sha256(header+b'\n'+array.tobytes(order='C')).hexdigest()


def save_suite(path, seeds, steps):
    """Never replace a verified trajectory set. Return its manifest."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f'Trajectory artifact already exists: {path}')
    arrays, entries = {}, []
    for pattern in PATTERNS:
        for seed in seeds:
            key = f'{pattern}_{seed}'
            points = np.ascontiguousarray(make_trajectory(pattern, seed, steps), dtype='<f8')
            arrays[key] = points
            entries.append(dict(key=key, pattern=pattern, seed=int(seed), steps=steps,
                                sha256=canonical_hash(points)))
    metadata = dict(schema=1, entries=entries, dtype='<f8',
                    note='Replay stored coordinates; regenerated trigonometry may differ by platform.')
    arrays['manifest'] = np.array(json.dumps(metadata, sort_keys=True))
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **arrays)
    return metadata


def load_suite(path):
    with np.load(path, allow_pickle=False) as data:
        manifest = json.loads(str(data['manifest']))
        if manifest.get('schema') != 1:
            raise ValueError('Unsupported trajectory schema')
        paths = {}
        for entry in manifest['entries']:
            points = data[entry['key']].copy()
            if len(points) != entry['steps']+1 or canonical_hash(points) != entry['sha256']:
                raise ValueError(f"Corrupt trajectory: {entry['key']}")
            points.flags.writeable = False
            paths[entry['key']] = points
    return manifest, paths

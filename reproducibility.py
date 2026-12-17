"""Preserve historical trajectory inputs and document portable hash semantics."""
import hashlib
import json
import platform
import sys
import numpy as np
from common import ROOT, write_json
from trajectories import save_suite, load_suite

QA = ROOT/'results'/'submission_qa'


def main():
    records = []
    for name, source in (('original', ROOT/'results'/'evaluation_manifest.json'),
                          ('improved', ROOT/'results'/'improved'/'evaluation_manifest.json')):
        old = json.loads(source.read_text(encoding='utf-8'))
        seeds = old.get('seeds', old.get('test_seeds'))
        target = QA/'replay'/f'{name}_test_trajectories.npz'
        if not target.exists():
            save_suite(target, seeds, old['steps'])
        manifest, paths = load_suite(target)
        old_hashes = {(e['pattern'], e['seed']): e['sha256'] for e in old['trajectories']}
        for entry in manifest['entries']:
            points = np.ascontiguousarray(paths[entry['key']], dtype='<f8')
            raw_hash = hashlib.sha256(points.tobytes()).hexdigest()
            if raw_hash != old_hashes[entry['pattern'], entry['seed']]:
                raise ValueError('Historical generator differs on this machine; do not relabel regenerated inputs')
        records.append(dict(study=name, trajectories=len(paths), raw_historical_hashes_match=True,
                            saved_path=target.relative_to(ROOT).as_posix()))
    sample = np.array([[100.25, 200.5], [102.125, 204.25]])
    from trajectories import canonical_hash
    endian_equal = canonical_hash(sample.astype('>f8')) == canonical_hash(sample.astype('<f8'))
    result = dict(passed=True, historical=records, endian_independent_hash=endian_equal,
                  python=sys.version, platform=platform.platform(), numpy=np.__version__,
                  findings=[
                      'Historical hashes used native-endian float64 bytes without a shape/dtype header.',
                      'New hashes include shape and explicit little-endian float64 C-order values.',
                      'Sin/cos and floating-point arithmetic may vary between platforms or library builds.',
                      'Only this Windows environment was executed; no cross-OS bitwise regeneration claim is made.',
                      'Replay saved coordinate arrays to obtain identical inputs instead of regenerating from seeds.',
                      'NPZ ZIP container bytes/timestamps are not used as semantic trajectory hashes.'
                  ])
    write_json(QA/'reproducibility.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()

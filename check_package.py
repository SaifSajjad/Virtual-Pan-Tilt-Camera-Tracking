"""Verify ZIP integrity and execute the extracted app/tests using existing Python."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from common import ROOT, write_json
from build_submission import NAME


def check(path, write_report=True):
    with tempfile.TemporaryDirectory(prefix='pan_tilt_package_') as directory:
        target = Path(directory)
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() is not None:
                raise ValueError('ZIP CRC verification failed')
            names = archive.namelist()
            forbidden = ('.venv', '__pycache__', 'archive/', '/checkpoints/', '/pilots/', '.pyc')
            assert not any(any(part in name for part in forbidden) for name in names)
            for name in names:
                resolved = (target/name).resolve()
                assert resolved.is_relative_to(target.resolve())
            archive.extractall(target)
        project = target/NAME
        manifest = json.loads((project/'SUBMISSION_MANIFEST.json').read_text())
        for relative, expected in manifest['files'].items():
            assert hashlib.sha256((project/relative).read_bytes()).hexdigest() == expected
        env = os.environ.copy()
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        commands = [('-m', 'unittest', 'discover', '-s', 'tests', '-v'),
                    ('demo.py', '--self-test'), ('verify_submission.py',),
                    ('demo.py', '--frames', '3', '--results')]
        records = []
        for args in commands:
            # The visible native window is tested in the workspace; package runs are headless.
            env['SDL_VIDEODRIVER'], env['SDL_AUDIODRIVER'] = 'dummy', 'dummy'
            completed = subprocess.run([sys.executable, *args], cwd=project, env=env,
                                       capture_output=True, text=True, encoding='utf-8', errors='replace')
            records.append(dict(command='python '+' '.join(args), exit_code=completed.returncode,
                                passed=completed.returncode == 0, output=completed.stdout+completed.stderr))
        result = dict(passed=all(r['passed'] for r in records), zip_name=Path(path).name,
                      files=len(names), manifest_hashes_verified=len(manifest['files']),
                      excluded_backups_caches_environments=True,
                      tested_from_extracted_copy=True, commands=records)
    if write_report:
        write_json(ROOT/'results'/'submission_qa'/'package_check.json', result)
    print(json.dumps({k: v for k, v in result.items() if k != 'commands'}, indent=2))
    if not result['passed']:
        for record in records:
            if not record['passed']:
                print(record['output'])
        raise RuntimeError('Extracted package integration test failed')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--no-report', action='store_true', help='Do not replace the working package-check evidence')
    args = parser.parse_args()
    check(args.zip, write_report=not args.no_report)

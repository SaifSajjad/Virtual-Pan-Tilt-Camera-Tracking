"""Create an explicit clean ZIP without deleting or moving working files."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
from common import ROOT

NAME = 'Virtual_Pan_Tilt_Camera_Tracking_Submission'


def selected_files():
    files = []
    for pattern in ('*.py', '*.md', '*.json', 'requirements*.txt', 'run_demo.bat'):
        files.extend(ROOT.glob(pattern))
    files.extend((ROOT/'tests').glob('*.py'))
    files.extend((ROOT/'models').glob('*.npz'))
    files.extend((ROOT/'models'/'improved').glob('q_seed*_alpha0.1.npz'))
    for p in (ROOT/'results').rglob('*'):
        if not p.is_file() or '__pycache__' in p.parts:
            continue
        relative = p.relative_to(ROOT/'results')
        # Current UI replaces redundant old UI PNGs; historical numeric records stay.
        if p.suffix == '.png' and p.name.startswith('ui_') and 'submission_qa' not in p.parts:
            continue
        if p.suffix.lower() in ('.csv', '.json', '.md', '.png', '.npz', '.log'):
            files.append(p)
    return sorted(set(files), key=lambda p: p.relative_to(ROOT).as_posix())


def build(output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(f'Refusing to replace an existing submission ZIP: {output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    files = selected_files()
    manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for p in files:
            relative = p.relative_to(ROOT).as_posix()
            archive.write(p, f'{NAME}/{relative}')
        archive.writestr(f'{NAME}/SUBMISSION_MANIFEST.json', json.dumps(dict(
            schema=1, files=manifest, note='SHA-256 for every included working file; manifest excludes itself.'), indent=2))
    print(f'Created {output} | {len(files)+1} files | {output.stat().st_size/1024/1024:.2f} MiB')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'submission'/f'{NAME}.zip')
    build(parser.parse_args().output)

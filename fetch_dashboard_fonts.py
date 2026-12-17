"""One-time asset preparation; the application itself never accesses the network."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import urllib.request

DEST = Path(__file__).resolve().parent/'assets'/'fonts'
BASE = 'https://raw.githubusercontent.com/google/fonts/main/'
FILES = {
    'SpaceGrotesk.ttf': 'ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf',
    'SpaceGrotesk-LICENSE.txt': 'ofl/spacegrotesk/OFL.txt',
    'SpaceMono-Regular.ttf': 'ofl/spacemono/SpaceMono-Regular.ttf',
    'SpaceMono-Bold.ttf': 'ofl/spacemono/SpaceMono-Bold.ttf',
    'SpaceMono-LICENSE.txt': 'ofl/spacemono/OFL.txt',
    'Ubuntu-Regular.ttf': 'ufl/ubuntu/Ubuntu-Regular.ttf',
    'Ubuntu-Medium.ttf': 'ufl/ubuntu/Ubuntu-Medium.ttf',
    'Ubuntu-LICENSE.txt': 'ufl/ubuntu/UFL.txt',
}


def fetch(item):
    name, relative = item
    path = DEST/name
    url = BASE+relative
    if not path.exists():
        with urllib.request.urlopen(url, timeout=25) as response:
            path.write_bytes(response.read())
    return dict(file=name, source=url, bytes=path.stat().st_size)


if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(fetch, FILES.items()))
    (DEST/'sources.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    print(records)

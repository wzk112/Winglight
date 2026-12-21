#!/usr/bin/env python3
"""Use the same attribution inventory for the app, GLB files and resource archive."""
import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]


def inventory():
    paths = {ROOT / name for name in (
        'LICENSE', 'NOTICE', 'THIRD_PARTY.md', 'ThirdParty/NOTICE.txt',
        'docs/EXPANSION_FLEETS.md', 'docs/EXPANSION_RIGHTS.md'
    )}
    paths.update(p for p in (ROOT / 'ThirdParty/Licenses').rglob('*') if p.is_file())
    for path in (ROOT / 'ThirdParty/Expansion').rglob('*'):
        if path.is_file() and (path.suffix.lower() in ('.md', '.txt', '.xml', '.json')
                               or path.name.upper().startswith(('COPYING', 'LICENSE', 'LICENCE', 'AUTHORS',
                                                                 'README', 'SHA256SUMS'))):
            paths.add(path)
    return sorted(paths)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    for source in inventory():
        target = args.destination / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

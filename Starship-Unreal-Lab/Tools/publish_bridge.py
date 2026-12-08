"""Publish a coherent, fixed local source bundle. Does not launch the editor."""
import ast
import hashlib
import json
import os
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
MODULES = ('presentation_checks', 'model_updates', 'wayfarer_bridge')


def publish():
    hashes = {}
    for name in MODULES:
        path = LAB/'Content/Python'/(name+'.py')
        raw = path.read_bytes()
        ast.parse(raw, filename=str(path))
        hashes[name] = hashlib.sha256(raw).hexdigest()
    generation = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    target = LAB/'Automation/CodeRelease.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        old = target.read_bytes()
        archive = target.parent/'CodeReleases'
        archive.mkdir(exist_ok=True)
        name = hashlib.sha256(old).hexdigest()+'.json'
        if not (archive/name).exists():
            (archive/name).write_bytes(old)
    tmp = target.with_suffix('.tmp')
    tmp.write_text(json.dumps({'generation': generation, 'modules': hashes}, indent=2), encoding='utf-8')
    os.replace(tmp, target)
    print(json.dumps({'generation': generation, 'published': str(target), 'opensEditor': False}))


if __name__ == '__main__':
    publish()

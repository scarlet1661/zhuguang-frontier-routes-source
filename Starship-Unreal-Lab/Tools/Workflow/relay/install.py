"""Install only the Wayfarer sidecar. No desktop restart or global model changes."""
import json
import hashlib
import os
import shutil
import sys
from pathlib import Path

name = 'wayfarer-work-relay'
here = Path(__file__).resolve().parent
config_dir = Path.home() / '.gemini/config'
config_path = config_dir / 'config.json'
sidecar = config_dir / 'sidecars' / name
project = 'c9482cd3-b27f-4a29-a09c-851972bf38c6'


def install():
    target = json.loads((config_dir / 'projects' / (project + '.json')).read_bytes())
    assert target['name'] == 'Starship-Unreal-Lab' and target['id'] == project
    sidecar.mkdir(parents=True, exist_ok=True)
    worker = sidecar / 'worker.py'
    revision = hashlib.sha256()
    for filename in ('worker.py', 'orders.py'):
        src = here / filename
        revision.update(src.read_bytes())
        dst = sidecar / filename
        tmp = dst.with_suffix('.installing')
        shutil.copyfile(src, tmp)
        os.replace(tmp, dst)
    windowless = Path(sys.executable).with_name('pythonw.exe')
    assert windowless.exists()
    spec = {'command': str(windowless), 'args': ['-I', '-X', 'utf8', str(worker)],
            'display_name': '逐光项目派工', 'description': '逐光专用工单的本地核对与续派 ' + revision.hexdigest()[:8],
            'restart_policy': 'on-failure'}
    spec_path = sidecar / 'sidecar.json'
    temp = spec_path.with_suffix('.installing')
    temp.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temp, spec_path)
    original = config_path.read_bytes()
    config = json.loads(original)
    desired = {'enabled': True, 'projectId': project}
    if config.get('sidecars', {}).get(name) != desired:
        config.setdefault('sidecars', {})[name] = desired
        backup = sidecar / 'before-first-install.config.json'
        if not backup.exists():
            backup.write_bytes(original)
        temp = config_path.with_name('config.wayfarer-installing')
        temp.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8')
        if config_path.read_bytes() != original:
            raise RuntimeError('Antigravity settings changed during install')
        os.replace(temp, config_path)
    print(sidecar)


if __name__ == '__main__':
    install()

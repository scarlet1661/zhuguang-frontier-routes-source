"""Photograph both mounting feet from the port side in the assembled TL-26."""
from pathlib import Path
import os
import shutil
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from TL26HelmSeatB7.scope import EV, PART, read, sha, write

BASE = EV / 'TL26HelmSeatB7'
OUT = EV / 'TL26HelmSeatB7R1'


def run():
    selected = read(OUT / 'selection.json')['after']
    plan = read(BASE / 'after/inspection-plan.json')
    plan['parts'] = [dict(id=name, **{key: row[key] for key in ('asset', 'triangles', 'slot')})
                     for name, row in selected.items()]
    # Same +Y sightline as the author's side view, inside the cabin wall.
    plan.update(shots=[dict(name='neck-port-side', eye=[977, -297, 108],
                            target=[977, -230, 108], hfov=59,
                            transforms=plan['shots'][0]['transforms'])],
                routes=[], openings=[], cycle=[], mechanisms=[])
    write(OUT / 'after/inspection-plan.json', plan)
    sys.modules.pop('scope', None)
    sys.path.insert(0, str(TOOLS / 'TL26Survey/batch02'))
    import client
    client.OUT = OUT
    stamp = read(BASE / 'shipping/after/720/capture.json')['inputs']
    build = next(p for p in (EV / 'TL26Batch02').glob('observer-*/build.json')
                 if read(p)['sha256'] == stamp['binary'])
    exe = build.parent / read(build)['binary']
    assert sha(exe) == stamp['binary']
    client.capture(exe, 'after', 1080, bundle_dir=OUT / 'mounted')
    folder = OUT / 'shipping/after/1080'
    run = read(folder / 'tl26-run.json')
    seat = next(m for m in run['meshes'] if m['id'] == PART)
    assert seat['triangles'] == 1778 and seat['material'] == 'MI_TL26_Surface'
    assert run['photosOnly'] and run['inspectionLightScale'] == .065
    assert read(folder / 'capture.json')['inputs']['fixture'] == stamp['fixture']


if __name__ == '__main__':
    sys.path.insert(0, str(TOOLS / 'K01Bedding'))
    from galley_upper_client import use_host_shell
    from service_wall_b3_client import background_scope
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    use_host_shell()
    with background_scope(OUT, task='TL26 B7R1 port-side neck joints'):
        run()

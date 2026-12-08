"""Ordinary-client wheel reveal and return, retaining the existing chart fixture."""
import json
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / 'Tools'))
from Workflow import plan, acceptance
from StarMap581.check_frames import STATES

out = lab / 'Automation/Evidence/StarMap661'
normal = out / 'normal'
baseline = out.parent / 'Canopy657/normal/static.json'


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode())


def validate_chart(report):
    assert report['passed'] and report['normalEntry'] and report['checks']['wheelHidesStations']
    assert all(report['checks'].values())
    overview, region, task = [item['view']['chart'] for item in report['samples']]
    assert {n['id'] for n in overview['nodes']} == {'primary', 'haven', 'mine_surface'}
    assert all(n['group'] for n in overview['nodes'] if n['id'] != 'primary')
    assert {n['id'] for n in region['nodes']} == {'haven', 'meadow', 'agri_surface'}
    assert all(not n['group'] for n in region['nodes'])
    assert task['focus'] == 'mine_surface' and task['visibleCount'] == 1


def prepare():
    current = plan.source_hashes()
    old = read(baseline)['sourceHashes']
    changed = [plan.SOURCE / n for n in sorted(set(current) | set(old)) if current.get(n) != old.get(n)]
    paths = changed + [Path(__file__), lab / 'Tools/Session370/capture.py']
    scope = plan.create(paths, task='MAIN661', publish=True, impacts=['ui', 'audit'], baseline=baseline,
                        scope_review='3D star chart overview, wheel-driven local station reveal and collapse. '
                        'Navigation controller, save and destination confirmation unchanged. '
                        'Check real wheel, orbit, task focus and click selection in the ordinary client.')
    write(normal / 'acceptance-plan.json', scope)
    write(normal / 'capture-plan.json', [dict(height=h, state=s) for h in (720, 1080) for s in STATES])
    print(scope['requiredChecks'])


def capture(height):
    from Session370 import capture as runner
    runner.OUT = out / 'terminal'
    runner.OUT.mkdir(exist_ok=True)
    runner.SHOTS = {108: STATES}
    runner.native_identity = lambda: out.parent / 'Relay435/native/20261110-190919-990478/online-at-hub.json'
    result = runner.capture(height, normal=normal)
    if not result.get('passed'):
        raise RuntimeError(result)
    folder = runner.OUT / f'shipping/{height}'
    assert runner.accepted(folder, result['sha256'], height)
    validate_chart(read(folder / 'phase-108.json')['presentationMetrics'])
    write(normal / f'client{height}.json', dict(result, output=str(folder), resolution=[height*16//9, height], normalEntry=True))


if __name__ == '__main__':
    if sys.argv[1] == 'plan':
        prepare()
    else:
        capture(int(sys.argv[1]))

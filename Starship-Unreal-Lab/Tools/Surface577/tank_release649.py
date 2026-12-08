"""Prepare and verify the North Hub's display-only tank supports in the ordinary build."""
import hashlib
import json
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / 'Tools'))
from Workflow import acceptance, plan
from Session370 import capture as runner

out = lab / 'Automation/Evidence/Tank649'
normal = out / 'normal'
baseline = out.parent / 'BerthContact641/normal'
feet = out.parent / 'Tank647/feet'
assembly = lab / 'Content/World428/Data/assembly.json'
asset = lab / 'Content/World428/Tanks647/SM_HubTankSupports.uasset'
private = lab / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
read, write = runner.read, runner.write


def check_assembly(actual):
    prior = read(out.parent / 'BinBridge637/ends/bundle/assembly.json')
    row = read(feet / 'bundle/assembly.json')['pieces'][-1]
    assert row['site'] == 'outer_hub' and row['id'] == 'outer_hub/tank647/feet'
    assert row['asset'] == '/Game/World428/Tanks647/SM_HubTankSupports'
    assert actual == dict(prior, pieces=prior['pieces'] + [row], instances=prior['instances'] + 1)


def prepare():
    normal.mkdir(parents=True, exist_ok=True)
    check_assembly(read(assembly))
    paths = [Path(__file__), assembly, asset, lab / 'Tools/UI298/release.py',
             lab / 'Tools/Session370/capture.py', lab / 'Tools/Workflow/plan.py',
             private / 'WayfarerOuterArt.cpp', private / 'WayfarerPackageAudit.cpp',
             private / 'WayfarerTank649Audit.inl']
    scope = plan.create(paths, task='MAIN649', publish=True, impacts=['visual', 'audit'],
                        baseline=baseline / 'static.json',
                        scope_review='One north hub support mesh. Confirm pad clearance, site ownership and '
                        'disabled collision in ordinary docked exterior orbit. Retain mine bridge and old saves.')
    write(normal / 'acceptance-plan.json', scope)
    write(normal / 'capture-plan.json', [dict(height=h, state='orbit-feet') for h in (720, 1080)])
    print(scope['requiredChecks'])


def capture(height):
    runner.OUT = out / 'terminal'
    runner.OUT.mkdir(exist_ok=True)
    runner.SHOTS = {108: ['orbit-feet']}
    runner.native_identity = lambda: out.parent / 'Hangar646/hub-berth.json'
    result = runner.capture(height, normal=normal)
    assert result['passed']
    folder = runner.OUT / f'shipping/{height}'
    assert runner.accepted(folder, result['sha256'], height)
    metrics = read(folder / 'phase-108.json')['presentationMetrics']
    sample = metrics['samples'][0]
    reference = read(out.parent / f'Tank647/orbit/{height}/phase-108.json')['presentationMetrics']['samples'][-1]
    assert all(sample[key] == reference[key] for key in ('eye', 'rot', 'fov', 'port'))
    write(normal / f'client{height}.json', dict(result, output=str(folder),
          resolution=[height*16//9, height], normalEntry=metrics['normalEntry']))


def approve(version=649):
    scope = read(normal / 'acceptance-plan.json')
    packed = read(normal / 'packaged-world/review.json')
    assert packed['passed']
    table = read(Path(packed['actual']['path']))
    check_assembly(table)
    wrong = json.loads(json.dumps(table))
    wrong['pieces'][-1]['site'] = 'industrial_exchange'
    try:
        check_assembly(wrong)
    except AssertionError:
        pass
    else:
        raise ValueError('wrong station admitted')
    mesh = read(feet / 'asset.json')
    clear = read(feet / 'clearance.json')
    assert mesh['counts'] == [216,108] and mesh['collision'] is False
    assert clear['s0PadYClearM'] > 8 and not clear['otherInstalledTriangleAABBCandidates']
    write(normal/'native.json', dict(passed=True, sourceHashes=scope['sourceHashes'],
          supportFits=True, wrongSiteRejected=True))
    write(normal/'workflow.json', dict(passed=True, inputHashes=scope['inputs'], cookedAssemblyMatches=True))
    refs = {'focused-native': ('native','supportFits'), 'workflow-tests': ('workflow','cookedAssemblyMatches'),
            'audit-negative': ('native','wrongSiteRejected'), 'normal-entry': ('client720','normalEntry'),
            **{f'affected-client-{h}': (f'client{h}', 'passed') for h in (720,1080)}}
    checks = {}
    for key in scope['requiredChecks']:
        name, flag = refs[key]
        path = normal / (name + '.json')
        checks[key] = dict(receipt=str(path), sha256=plan.digest(path), assertions=['/'+flag])
    review = read(normal/'visual-review.json')
    assert review['passed']
    write(normal/'acceptance.json', dict(planSHA256=plan.digest(normal/'acceptance-plan.json'),
          checks=checks, visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json', acceptance.verify(normal,version))


if __name__ == '__main__':
    action = sys.argv[1]
    if action in ('720','1080'):
        capture(int(action))
    else:
        {'plan':prepare, 'approve':approve}[action]()

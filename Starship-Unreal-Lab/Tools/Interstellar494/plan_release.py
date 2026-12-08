"""Freeze the combined release scope after all source/audit changes are ready."""
import ast,sys,copy,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Interstellar494';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan

def main():
    old=read(L/'Automation/Evidence/Cabin483/ordinary-assets.json');v=copy.deepcopy(old)
    accepted=read(L/'Automation/Evidence/Loading493/integration.json')
    replace={x['id']:x['after'] for x in accepted['meshReplacements']}
    for row in v['meshes']:
        if row['id'] in replace:
            p=L/('Content/'+replace[row['id']].removeprefix('/Game/')+'.uasset')
            row.update(target=p.relative_to(L).as_posix(),source=str(p),sha256=sha(p))
    binding=L/'Content/Vessels/C03/bindings.json';v['bindings'].update(sha256=sha(binding))
    v['cookDirectories'].append('/Game/Wayfarer/Inspection484')
    for row in accepted['assets']:
        p=Path(row['target']);assert sha(p)==row['sha256']
        if not p.name.startswith('SM_'):v['dependencies'][p.relative_to(L).as_posix()]=sha(p)
    v.update(task='MAIN494',installed=False,normalClientBuilt=False,acceptanceSource=str(L/'Automation/Evidence/Loading493/review.json'))
    write(E/'ordinary-assets.json',v)
    p=L/'Tools/UI298/release.py';t=p.read_text('utf8')
    a="vessel=read(E/('Cabin483/ordinary-assets.json' if version>=483 else";b="vessel=read(E/('Interstellar494/ordinary-assets.json' if version>=494 else 'Cabin483/ordinary-assets.json' if version>=483 else"
    assert t.count(a)==1
    backup=E/'production-before/Tools/UI298/release.py';backup.parent.mkdir(parents=True,exist_ok=True);assert not backup.exists();backup.write_bytes(p.read_bytes())
    t=t.replace(a,b,1)
    a="('Content','Wayfarer','Inspection483'))))";b="('Content','Wayfarer','Inspection483')) or (version>=494 and rel.parts[:3]==('Content','Wayfarer','Inspection484'))))"
    assert t.count(a)==1;t=t.replace(a,b,1);p.write_bytes(t.encode())
    paths={r['path'] for r in read(E/'source-integration.json')['files']+read(E/'audit-integration.json')['files']}
    baseline=L/'Automation/Evidence/Cabin483/normal/static.json'
    current=plan.source_hashes();prior=read(baseline)['sourceHashes']
    paths.update((plan.SOURCE/n).as_posix() for n,h in current.items() if prior.get(n)!=h)
    paths.update(p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.cpp','.inl','.json'))
    paths.update(('Tools/UI298/release.py','Config/DefaultGame.ini','Automation/Evidence/Interstellar494/ordinary-assets.json'))
    scope='Publish previously native-tested interstellar manufacturing/navigation/economy MAIN487-491 plus actual three-process MAIN492 720p evidence. Only new gameplay-code delta is presentation ownership/countdown/cancel visibility, reachable foreign default and removal of duplicate legacy quote rows (no price/storage/route rule change). New native display regression; 720p resumes proven outbound checkpoint, 1080p exercises previously unobserved manufacturing family and normal roundtrip. P14/P15 exact native and isolated two-resolution lighting evidence reused; ordinary client verifies one installed deck view per resolution. Ten unchanged cabin lights/exposure remain protected. No unrelated interface, old trade or cargo regressions. Historical 12 shared-core failures remain; not all-green.'
    pl=plan.create(sorted(paths),task='MAIN494',publish=True,impacts=['navigation','shared-ui','visual'],surfaces=4,
        baseline=baseline,scope_review=scope)
    write(O/'acceptance-plan.json',pl)
    from Interstellar494.capture import shots
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in list(shots(h).values())+[['lift-deck-installed']] for n in names])
    for name in paths:
        if name.endswith('.py'):ast.parse((L/name).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,assetIdentity=True))
    from Session370 import capture as runner
    assert runner.campaign_flags(494)==['-WayfarerInterstellar492','-WayfarerDisplay494']
    runner.SHOTS=shots(720)
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=[126,127],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(p/'status.json',r);assert not runner.accepted(p,'new',720)
        r.update(sha256='new',pid=123);write(p/'status.json',r);assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=pl['sourceHashes'],missingStaleRunningRejected=True))
    write(O/'cpu.json',dict(passed=False,sourceHashes=pl['sourceHashes'],scope=scope,nativePending=True))
    print(dict(checks=pl['requiredChecks'],images=len(read(O/'capture-plan.json')),sourceChanges=len(pl['sourceDelta'])))

if __name__=='__main__':main()

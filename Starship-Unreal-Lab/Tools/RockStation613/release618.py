"""Release the installed mine service-module LOD0 instead of the fixed distant LOD2."""
import copy
import os
from pathlib import Path
import shutil
import subprocess
import sys
from release615 import lab,e,load,write
from Workflow import acceptance,plan
from Workflow.builds import digest
from RockStation613 import desktop_capture

out=e/'ServiceLOD618'
normal=out/'normal'
previous=e/'Cavern615'
probe=e/'CutFace616/service-lod'
table=probe/'bundle/assembly.json'
site_table=lab/'Content/World428/Data/assembly.json'
module='belt_mine/reuse00'


def only_lod(old,new):
    expected=copy.deepcopy(old)
    row,=[r for r in expected['pieces'] if r['id']==module]
    assert row['forcedLod']==3 and row['asset']=='/Game/World428/Reuse/SM_W02_Relay_ServiceModule'
    row['forcedLod']=1
    assert new==expected,'Other station data changed'


def ordinary():
    sys.path.insert(0,str(lab/'Tools/UI298'))
    import release
    release.OUT=normal
    release.DEST=lab/'Builds/Wayfarer-Playable-618'
    return release


def prepare():
    normal.mkdir(parents=True,exist_ok=True)
    only_lod(load(site_table),load(table))
    assert digest(site_table)==load(previous/'assets/verified.json')['assemblySHA']
    assert plan.source_hashes()==load(previous/'normal/static.json')['sourceHashes']
    paths=[table.relative_to(lab).as_posix(),'Tools/UI298/release.py','Tools/Session370/capture.py',
           'Tools/Workflow/plan.py','Tools/RockStation613/release618.py','Tools/RockStation613/service_module_lod.py']
    p=plan.create(paths,task='MAIN618',publish=True,impacts=['visual'],baseline=previous/'normal/static.json',
        scope_review='Single mine instance uses its original LOD0. All other data, collision assets and program sources match MAIN615. Check the existing three approach/berth views and route normally.')
    assert not p['fullRegression'] and p['sourceHashes']==load(previous/'normal/static.json')['sourceHashes']
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in desktop_capture.states])
    print(p['requiredChecks'])


def capture(h):
    desktop_capture.out,desktop_capture.normal=out,normal
    desktop_capture.capture(h)


def evidence():
    from Session370 import capture as runner
    p=load(normal/'acceptance-plan.json')
    source=p['sourceHashes']
    original=load(previous/'assembly-candidate.json')
    only_lod(original,load(table))
    readback=load(probe/'verified-comparison.json')
    for record,level in zip(readback['actualComponents'],[3,1],strict=True):
        assert digest(Path(record['file']))==record['sha256'] and record['forcedLOD']==level
    lods=load(probe/'native-lods.json')
    mesh=lab/'Content/World428/Reuse/SM_W02_Relay_ServiceModule.uasset'
    assert digest(mesh)==lods['meshSHA'] and [r['triangles'] for r in lods['lods']]==[1372,956,300]
    packed=load(normal/'packaged-world/review.json')
    assert packed['passed'] and packed['actual']['sha256']==digest(table)
    write(normal/'cpu.json',dict(passed=True,sourceHashes=source,onlyExistingRenderLOD=True,
        originalMeshSHA=digest(mesh),nativeLods=lods['lods'],componentReadback=readback['actualComponents']))
    bad=load(table)
    other=next(row for row in bad['pieces'] if row['id']=='belt_mine/reuse03')
    other['forcedLod']=1
    try:only_lod(original,bad)
    except AssertionError:pass
    else:raise AssertionError('Accidental other-instance LOD change was accepted')
    write(normal/'audit-negative.json',dict(passed=True,sourceHashes=source,otherInstanceRejected=True))
    assert runner.campaign_flags(618)==['-WayfarerCavern615']
    checks={}
    def check(key,file,assertions):
        receipt=normal/file
        checks[key]=dict(receipt=str(receipt),sha256=digest(receipt),assertions=['/'+a for a in assertions])
    write(normal/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],ordinaryDispatch=True,packagedTableMatches=True))
    check('workflow-tests','workflow-tests.json',['ordinaryDispatch','packagedTableMatches'])
    check('focused-native','cpu.json',['onlyExistingRenderLOD'])
    if 'audit-negative' in p['requiredChecks']:check('audit-negative','audit-negative.json',['otherInstanceRejected'])
    pics=[]
    for h in (720,1080):
        file=normal/f'client{h}.json'
        r=load(file);folder=Path(r['output'])
        assert r['passed'] and r['normalEntry'] and r['sha256']==load(normal/'plan.json')['normalExecutableSHA']
        route=load(folder/'phase-108.json')['presentationMetrics']
        desktop_capture.metrics(route)
        baseline=load(previous/f'terminal/shipping/{h}/phase-108.json')['presentationMetrics']
        for s,b in zip(route['samples'],baseline['samples'],strict=True):
            assert all(s[k]==b[k] for k in ['file','fov','siteCameraCm','siteRoot','exposure','sunRot','fillRot']),s['file']
            from north_drift import xyz
            assert max(abs(xyz(s['rotation'])-xyz(b['rotation'])))<.001
            raw=folder/s['file']
            assert digest(raw)==load(folder/'originals.json')[s['file']]
            pics.append(dict(height=h,state=raw.stem,path=str(raw),sha256=digest(raw),sourceReceipt=str(file)))
        check(f'affected-client-{h}',file.name,['passed'])
    check('normal-entry','client720.json',['normalEntry'])
    assert set(checks)==set(p['requiredChecks'])
    decision=load(out/'visual-decision.json')
    assert decision['accepted'] and decision['reviewedImages']=={v['path']:v['sha256'] for v in pics}
    write(normal/'visual-review.json',dict(passed=True,sha256=load(normal/'plan.json')['normalExecutableSHA'],images=pics,
                                           judgement=decision['judgement']))
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,618))


def install():
    release=ordinary();client=release.playable
    before=previous/'assembly-candidate.json'
    assert digest(site_table) in (digest(before),digest(table))
    if not (normal/'installed.json').exists():
        assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
        client.OUT,client.DEST,client.paths,client.OLD=normal,release.DEST,release.paths,previous/'normal/installed.json'
        client.install(615,618)
    installed=load(normal/'installed.json')
    assert installed['installed'] and installed['version']==618
    if digest(site_table)!=digest(table):
        tmp=site_table.with_name('assembly-MAIN618.tmp')
        assert not tmp.exists()
        shutil.copy2(table,tmp)
        assert digest(tmp)==digest(table) and digest(site_table)==digest(before)
        os.replace(tmp,site_table)
    prior=previous/'desktop-installation.json'
    d=load(prior);exe=Path(d['executable'])
    assert digest(exe)==load(normal/'plan.json')['normalExecutableSHA']
    for row in d['links']:
        assert digest(Path(row['path']))==row['sha256'] and Path(row['target'])==exe
        assert '-WayfarerDesktopProfile' in row['arguments'] and '-UserDir=' in row['arguments']
    d.update(version=618,executableSha256=digest(exe),programReceipt=str(normal/'installed.json'),
             priorReceipt=str(prior),installedAssemblySHA=digest(site_table))
    write(out/'desktop-installation.json',d)
    subprocess.run([sys.executable,'-B',str(lab/'Tools/Workflow/versions.py')],cwd=lab,check=True)


if __name__=='__main__':
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    else:{'plan':prepare,'build':lambda:ordinary().build(618),'approve':evidence,'install':install}[action]()

"""Publish the gantry skin only after reviewing both ordinary-client voyages."""
import os
import shutil
import sys
from pathlib import Path
import numpy as np
from release615 import lab, e, load, write
from Workflow import acceptance, plan
from Workflow.builds import digest
from RockStation613 import desktop_capture
from Session370 import capture as runner
from north_drift import xyz

out=e/'Gantry618'
review=out/'review'
normal=out/'normal'
previous=e/'ServiceLOD618'
table=review/'assembly-candidate.json'
live_table=lab/'Content/World428/Data/assembly.json'
mesh=Path('Content/World428/Gantry619/Meshes/SM_W04_Mine_LoaderGantry.uasset')
asset=lab/'Automation/Work/Release382Assets'/mesh
source=plan.SOURCE/'WayfarerRuntime/Private/WayfarerOuterArt.cpp'

def ordinary():
    sys.path.insert(0,str(lab/'Tools/UI298'))
    import release
    release.OUT,release.DEST=normal,lab/'Builds/Wayfarer-Playable-619'
    return release

def prove_change():
    prior=load(previous/'normal/packaged-world/review.json')['actual']
    before=Path(prior['path'])
    assert digest(before)==prior['sha256']
    old=load(before)
    new=load(table)
    row,=[r for r in new['pieces'] if r['id']=='belt_mine/000']
    native=load(review/'reopen.json')
    assert native==load(review/'import.json') and native['counts']==[484,176]
    assert row.pop('visualAsset')==native['asset'] and new==old
    assert row['asset']==load(review/'admission.json')['query'] and native['simpleColliders']==0
    assert native['sharedQueryBoxMatches'] and digest(asset)==load(review/'import-asset.json')['sha256']

def prepare():
    prove_change()
    paths=[source,table,asset,Path(__file__),'Tools/Session370/capture.py',
           'Tools/UI298/release.py','Tools/Workflow/plan.py','Tools/RockStation613/crew_module_asset.py']
    p=plan.create(paths,task='MAIN619',publish=True,impacts=['visual'],baseline=previous/'normal/static.json',
                  scope_review='Only the belt mine loader gantry visual override is added; its original collider, placement and light remain. Review gantry legs during approach and docking on a return voyage.')
    assert not p['fullRegression'] and p['sourceDelta']==[source.as_posix()]
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in desktop_capture.states])

def capture(h):
    desktop_capture.out,desktop_capture.normal=out,normal
    desktop_capture.capture(h)

def compare():
    photos=[]
    for h in (720,1080):
        receipt=normal/f'client{h}.json'
        client=load(receipt)
        folder=Path(client['output'])
        assert client['passed'] and client['baseVersion']==619 and client['height']==h
        actual=runner.read(folder/'phase-108.json')['presentationMetrics']
        desktop_capture.metrics(actual)
        base=previous/f'terminal/shipping/{h}'
        baseline=runner.read(base/'phase-108.json')['presentationMetrics']
        for a,b in zip(actual['samples'],baseline['samples'],strict=True):
            for k in ('file','fov','siteRoot','exposure','sunRot','fillRot'):assert a[k]==b[k],k
            assert np.allclose(xyz(a['siteCameraCm']),xyz(b['siteCameraCm']),atol=.02,rtol=0)
            assert np.allclose(xyz(a['rotation']),xyz(b['rotation']),atol=.001,rtol=0)
            f=folder/a['file']
            sha=digest(f)
            assert sha==load(folder/'originals.json')[f.name]
            photos.append(dict(height=h,state=f.stem,path=str(f),sha256=sha,sourceReceipt=str(receipt)))
    return photos

def verify():
    prove_change()
    p=load(normal/'acceptance-plan.json')
    assert p['sourceHashes']==plan.source_hashes()
    packed=load(normal/'packaged-world/review.json')
    assert packed['passed'] and packed['actual']['sha256']==digest(table)
    write(normal/'cpu.json',dict(passed=True,onlyGantry=True,sourceHashes=p['sourceHashes'],native=load(review/'reopen.json')))
    assert runner.campaign_flags(619)==['-WayfarerCavern615']
    write(normal/'workflow-tests.json',dict(passed=True,ordinaryDispatch=True,packagedAssemblyMatched=True,inputHashes=p['inputs']))
    photos=compare()
    decision=load(out/'visual-decision.json')
    assert decision['accepted'] and decision['reviewedImages']=={r['path']:r['sha256'] for r in photos}
    write(normal/'visual-review.json',dict(passed=True,sha256=load(normal/'plan.json')['normalExecutableSHA'],
          images=photos,judgement=decision['judgement']))
    refs={}
    for name,file,flags in [('workflow-tests','workflow-tests',['ordinaryDispatch','packagedAssemblyMatched']),('focused-native','cpu',['onlyGantry']),
                           ('affected-client-720','client720',['passed']),('affected-client-1080','client1080',['passed']),('normal-entry','client720',['normalEntry'])]:
        f=normal/(file+'.json')
        refs[name]=dict(receipt=str(f),sha256=digest(f),assertions=['/'+s for s in flags])
    assert refs.keys()==p['requiredChecks'].keys()
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=refs,visualReview=str(normal/'visual-review.json')))
    return acceptance.verify(normal,619)

def install():
    verify()
    r=ordinary()
    client=r.playable
    prior=load(previous/'desktop-installation.json')
    assert digest(live_table) in (prior['installedAssemblySHA'],digest(table))
    project_asset=lab/mesh
    assert not project_asset.exists() or digest(project_asset)==digest(asset)
    if not (normal/'installed.json').exists():
        client.OUT,client.DEST,client.paths,client.OLD=normal,r.DEST,r.paths,previous/'normal/installed.json'
        client.install(618,619)
    installed=load(normal/'installed.json')
    assert installed['installed'] and installed['version']==619
    for src,dst in [(asset,project_asset),(table,live_table)]:
        if dst.is_file() and digest(dst)==digest(src):continue
        dst.parent.mkdir(exist_ok=True,parents=True)
        tmp=dst.with_name(dst.name+'.MAIN619.tmp')
        assert not tmp.exists()
        shutil.copy2(src,tmp)
        assert digest(tmp)==digest(src)
        os.replace(tmp,dst)
    exe=Path(prior['executable'])
    assert digest(exe)==load(normal/'plan.json')['normalExecutableSHA']
    for item in prior['links']:
        assert digest(Path(item['path']))==item['sha256'] and Path(item['target'])==exe
        assert '-WayfarerDesktopProfile' in item['arguments'] and '-UserDir=' in item['arguments']
    prior.update(version=619,executableSha256=digest(exe),programReceipt=str(normal/'installed.json'),
                 priorReceipt=str(previous/'desktop-installation.json'),installedAssemblySHA=digest(live_table))
    write(out/'desktop-installation.json',prior)

if __name__=='__main__':
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    else:{'plan':prepare,'build':lambda:ordinary().build(619),'compare':lambda:write(out/'ordinary-photos.json',compare()),'install':install}[action]()

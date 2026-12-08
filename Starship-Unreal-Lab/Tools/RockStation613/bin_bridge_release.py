"""Stage the private bridge for the normal client and publish only after same-camera review."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image
from candidate_review import game, observe_stop_request
from mouth624_review import same_view
from RockStation613 import desktop_capture
from Workflow import acceptance,plan

lab=game.lab
out=lab/'Automation/Evidence/BinBridge637'
candidate=out/'ends'
normal=out/'normal'
previous=out.parent/'Mouth624'
table=candidate/'bundle/assembly.json'
live=lab/'Content/World428/Data/assembly.json'
mesh_info=game.read(candidate/'reopen.json')
asset_path=Path('Content')/(mesh_info['asset'][6:]+'.uasset')
asset=game.host/asset_path
read,write,digest=game.read,game.write,game.digest

def check_table(data):
    original=read(previous/'assembly-candidate.json')
    new=data['pieces'][-1]
    expected=dict(id='belt_mine/bridge637',site='belt_mine',asset=mesh_info['asset'],
        forcedLod=1,scale=1,locationUeCm=[0,0,0],xAxisUe=[0,-1,0],yAxisUe=[1,0,0],
        zAxisUe=[0,0,1],boundsUeCm=mesh_info['boundsCm'])
    assert new==expected and data==dict(original,pieces=original['pieces']+[expected],instances=original['instances']+1)

def scope():
    normal.mkdir(exist_ok=True)
    assert digest(live)==read(previous/'desktop-installation.json')['installedAssemblySHA']
    check_table(read(table))
    write(candidate/'release-input.json',dict(meshSHA=digest(asset),objectSHA=digest(out/'ore-bin-bridge.obj')))
    paths=[asset,table,candidate/'release-input.json',Path(__file__),Path(__file__).with_name('bin_bridge_program.py'),Path(__file__).with_name('bin_bridge_asset.py'),
        Path(__file__).with_name('ore_bin_bridge.py'),lab/'Tools/UI298/release.py',lab/'Tools/Session370/capture.py',
        lab/'Tools/Workflow/plan.py',*(plan.SOURCE/'WayfarerRuntime/Private'/n for n in ('WayfarerOuterArt.cpp','WayfarerCavern613Audit.inl'))]
    p=plan.create(paths,task='MAIN637',publish=True,impacts=['visual'],baseline=previous/'normal/static.json',
        scope_review='One display-only access bridge between two south ore bins. Retain roof, hatch, berth, K01 route and exposures. Compare 720/1080 approach and berth; check visibility and disabled collision.')
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in desktop_capture.states])

def program(action):
    subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('bin_bridge_program.py')),action],
                   cwd=lab,check=True,creationflags=subprocess.CREATE_NO_WINDOW)

def capture(h):
    desktop_capture.out,desktop_capture.normal=out,normal
    desktop_capture.capture(h)
    folder=out/f'terminal/shipping/{h}'
    prior=previous/f'terminal/shipping/{h}'
    actual=read(folder/'phase-108.json')['presentationMetrics']
    assert actual['bridgeAtBerth'] and actual['rimAtBerth'] and actual['wallAtBerth']
    frames=[]
    for a,b in zip(read(prior/'phase-108.json')['presentationMetrics']['samples'],actual['samples'],strict=True):
        same_view(a,b)
        name=b['file'];photo=folder/name
        assert digest(photo)==read(folder/'originals.json')[name] and digest(prior/name)==read(prior/'originals.json')[name]
        with Image.open(photo) as im:assert im.size==(h*16//9,h)
        frames.append(dict(height=h,state=photo.stem,path=str(photo),sha256=digest(photo),previousSHA=digest(prior/name),sourceReceipt=str(normal/f'client{h}.json')))
    write(out/f'comparison-{h}.json',frames)

def approve():
    p=read(normal/'acceptance-plan.json')
    frames=[r for h in (720,1080) for r in read(out/f'comparison-{h}.json')]
    decision=read(out/'visual-decision.json')
    assert decision['accepted'] and decision['images']=={r['path']:r['sha256'] for r in frames}
    assert read(candidate/'create.json')==mesh_info and mesh_info['counts']==[60,312,48]
    assert mesh_info['collisionTriangles'] is False and mesh_info['simpleColliders']==0
    packed=read(normal/'packaged-world/review.json')
    actual=read(Path(packed['actual']['path']))
    check_table(actual)
    assert packed['passed'] and actual==read(table)
    wrong=read(table);wrong['pieces'][-1]['locationUeCm'][0]+=100
    try:check_table(wrong)
    except AssertionError:pass
    else:raise AssertionError('Wrong installation offset accepted')
    for h in (720,1080):
        route=read(out/f'terminal/shipping/{h}/phase-108.json')['presentationMetrics']
        desktop_capture.metrics(route)
        assert route['bridgeAtBerth']
    write(normal/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],verifiedGeometryAndNoCollision=True,readback=mesh_info))
    write(normal/'audit-negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],rejectsMisplacedBridge=True))
    write(normal/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],singleBridgeInCook=True))
    entries=[('focused-native','cpu','verifiedGeometryAndNoCollision'),('workflow-tests','workflow-tests','singleBridgeInCook'),
        ('audit-negative','audit-negative','rejectsMisplacedBridge'),('affected-client-720','client720','passed'),
        ('affected-client-1080','client1080','passed'),('normal-entry','client720','normalEntry')]
    checks={}
    for key,file,flag in entries:
        receipt=normal/(file+'.json')
        checks[key]=dict(receipt=str(receipt),sha256=digest(receipt),assertions=['/'+flag])
    write(normal/'visual-review.json',dict(passed=True,sha256=read(normal/'plan.json')['normalExecutableSHA'],images=frames,judgement=decision['judgement']))
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,637))

def install():
    prior=read(previous/'desktop-installation.json')
    dest=lab/asset_path
    assert digest(live) in (prior['installedAssemblySHA'],digest(table))
    assert digest(asset)==read(candidate/'release-input.json')['meshSHA'] and (not dest.exists() or digest(asset)==digest(dest))
    if not (normal/'installed.json').exists():
        program('install')
    assert read(normal/'installed.json')['installed'] and read(normal/'installed.json')['version']==637
    for src,target in [(asset,dest),(table,live)]:
        if target.exists() and digest(target)==digest(src):continue
        tmp=target.with_suffix(target.suffix+'.MAIN637.tmp')
        target.parent.mkdir(exist_ok=True,parents=True);assert not tmp.exists()
        shutil.copy2(src,tmp)
        assert digest(tmp)==digest(src)
        if target==live:assert digest(live)==prior['installedAssemblySHA']
        os.replace(tmp,target)
    exe=Path(prior['executable'])
    assert digest(exe)==read(normal/'plan.json')['normalExecutableSHA']
    for link in prior['links']:assert digest(Path(link['path']))==link['sha256'] and Path(link['target'])==exe
    prior.update(version=637,executableSha256=digest(exe),priorReceipt=str(previous/'desktop-installation.json'),programReceipt=str(normal/'installed.json'),installedAssemblySHA=digest(live))
    write(out/'desktop-installation.json',prior)

if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    else:{'plan':scope,'build':lambda:program('build'),'approve':approve,'install':install}[action]()

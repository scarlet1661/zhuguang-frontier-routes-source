"""Use the installed 737 executable for both isolated art review and the content-only release."""
import os
from pathlib import Path
import shutil
import sys

from assets import CONTENT, HOST, LAB, OUT, PREVIOUS, PREFIX

sys.path[:0]=[str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
import release
from candidate_review import game,observe_stop_request
from Workflow import acceptance,plan

normal=OUT/'normal'
prior=PREVIOUS/'normal'
program=LAB/'Builds/Wayfarer-Playable-738-r3/Windows'
old=game.read(prior/'static.json')
stems=('rack-stock','locker-terminal','rack-issued','pump-ready','pump-withdraw','pump-insert','pump-locked')

def replace_asset(src,dst,expected):
    if game.digest(src)!=expected:
        raise ValueError(f'Asset changed: {src}')
    tmp=dst.with_suffix('.stage738')
    shutil.copy2(src,tmp)
    assert game.digest(tmp)==expected
    os.replace(tmp,dst)

def stage():
    normal.mkdir(exist_ok=True)
    assets=plan.PUMP_738
    assert game.read(OUT/'reopen.json')==game.read(OUT/'import.json')
    bundle=OUT/'bundle'
    assert game.digest(bundle/'files.json')==plan.PUMP_BUNDLE_738
    members=[ln.split('"')[3].split('HostProject/',1)[1] for ln in (bundle/'io.txt').read_text('utf-8-sig').splitlines()]
    assert {Path(m).with_suffix('.uasset').as_posix() for m in members}==assets.keys()
    game.guard.idle(HOST)
    for rel,sha in assets.items():
        saved=OUT/'native'/rel
        source=HOST/rel
        backup=OUT/'rollback-editor'/rel
        if not saved.exists():
            assert game.digest(source)==sha
            saved.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(source,saved)
        assert game.digest(saved)==sha
        # This host also owns the immutable input path recorded by the 737 release.
        if game.digest(source)==sha:
            replace_asset(backup,source,game.digest(backup))
        assert game.digest(source)==game.digest(backup)
    files={n:(Path(old['root'])/n,v) for n,v in old['hashes'].items()}
    guide='开始游玩.txt'
    previous_text=files[guide][0].read_bytes()
    assert previous_text.count(b'MAIN737')==1
    (normal/guide).write_bytes(previous_text.replace(b'MAIN737',b'MAIN738'))
    files[guide]=(normal/guide,game.digest(normal/guide))
    entries=game.read(bundle/'files.json')
    assert set(entries)=={PREFIX+suffix for suffix in ('.pak','.utoc','.ucas')}
    files.update({'WayfarerCandidate/Content/Paks/'+n:(bundle/n,v) for n,v in entries.items()})
    for n,(src,sha) in files.items():
        dst=program/n
        assert not {'saved','playerdata','userdir'}.intersection(part.lower() for part in Path(n).parts)
        if not dst.exists():
            dst.parent.mkdir(exist_ok=True,parents=True)
            os.link(src,dst)
        assert game.digest(dst)==sha,n
    assert files.keys()=={f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}
    game.write(normal/'static.json',dict(old,version=738,root=str(program),exe=str(program/game.exe),
        launcher=str(program/'逐光.exe'),hashes={n:v for n,(_,v) in files.items()}))
    game.write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in stems])

def photograph(height):
    folder=normal/'shipping'/str(height)
    if not (folder/'captures.json').exists():
        # Use the same normal observer, seed, FOV, fixed timestep and cameras as the baseline.
        game.capture('PumpCore737',base_version=738,base_content_only=True,folder=folder,height=height,
                     seed=PREVIOUS/str(height)/'crew-seed.json',fixed_step=True)
    cap=game.read(folder/'captures.json')
    base=game.read(PREVIOUS/str(height)/'captures.json')
    phase=game.read(folder/'phase-110.json')
    safety=game.read(folder/'client-safety.json')
    assert cap['clientSha256']==base['clientSha256']==game.digest(program/game.exe) and not cap['testOnly']
    assert phase['passed'] and phase['actualPackagedClient'] and phase['presentationMetrics']['normalEntry']
    assert not any(phase[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    pose=lambda f:(f['file'],f['cameraLocal'],f['targetLocal'],f['rackVisible'],f['benchVisible'])
    assert list(map(pose,cap['samples']))==list(map(pose,base['samples']))
    assert all(game.digest(folder/n)==v for n,v in cap['images'].items())
    assert cap['images']['rack-stock.png']!=base['images']['rack-stock.png']
    game.write(normal/f'client{height}.json',dict(passed=True,normalEntry=True,sha256=cap['clientSha256'],pid=None,
        resolution=[height*16//9,height],output=str(folder),nativeWindows=0,osInput=False,personalSaveAccessed=False,
        sameCameraAndSeed=True,testOnly=False,checks=str(folder/'phase-110.json')))

def approve():
    decision=game.read(OUT/'visual-decision.json')
    assert decision['approved'] and all(game.digest(OUT/k)==sha for k,sha in decision['reviewed'].items())
    release.playable.idle()
    game.guard.idle(LAB)
    for rel,sha in plan.PUMP_738.items():
        dst=LAB/rel
        if game.digest(dst)!=sha:
            assert game.digest(dst)==game.digest(OUT/'rollback-editor'/rel)
            replace_asset(OUT/'native'/rel,dst,sha)
    inputs=[LAB/n for n in plan.PUMP_738]+[Path(__file__),Path(__file__).with_name('refine.py'),Path(__file__).with_name('engraving.py'),
        Path(__file__).with_name('assets.py'), LAB/'Tools/PumpCore737/assets.py',Path(game.__file__),Path(plan.__file__),Path(acceptance.__file__),
        Path(release.playable.__file__)]
    scope=plan.create(inputs,task='MAIN738',publish=True,baseline_runtime=True,baseline=prior/'static.json',surfaces=3,
        scope_review='C-02 grip and recessed lettering cut into the actual pump collar and the front of the shelf casting. Only these two cosmetic meshes replace 737. Check the loaded and empty shelf, the rotated pump and the existing exchange motion using the 737 binary.')
    game.write(normal/'acceptance-plan.json',scope)
    lock=acceptance.freeze(normal,738)
    binarySHA=old['hashes'][game.exe.as_posix()]
    game.write(normal/'plan.json',dict(version=738,testOnly=False,hostRestored=True,normalExecutableSHA=binarySHA,acceptancePlanSHA256=lock['planSHA256']))
    game.write(normal/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],reopen=game.read(OUT/'reopen.json'),
        restored737Host=all(game.digest(HOST/k)==game.digest(OUT/'rollback-editor'/k) for k in plan.PUMP_738)))
    game.write(normal/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],bundle=game.read(OUT/'bundle/files.json')))
    rows=[]
    for height in (720,1080):
        folder=normal/'shipping'/str(height)
        for f,sha in game.read(folder/'captures.json')['images'].items():
            rows.append(dict(height=height,state=Path(f).stem,path=str(folder/f),sha256=sha,sourceReceipt=str(normal/f'client{height}.json')))
    game.write(normal/'visual-review.json',dict(passed=True,sha256=binarySHA,images=rows,assessment=str(OUT/'visual-decision.json')))
    routes={'workflow-tests':'workflow','focused-native':'native','normal-entry':'client720','affected-client-720':'client720','affected-client-1080':'client1080'}
    checks={}
    for name in scope['requiredChecks']:
        f=normal/(routes[name]+'.json')
        checks[name]=dict(receipt=str(f),sha256=game.digest(f),assertions=['/normalEntry' if name=='normal-entry' else '/passed'])
    game.write(normal/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(normal/'visual-review.json'),checks=checks))

def install():
    previous=game.read(PREVIOUS/'desktop-installation.json')
    assert all(game.digest(Path(i['path']))==i['sha256'] for i in previous['links'])
    if not (normal/'installed.json').exists():
        client=release.playable
        client.OUT,client.DEST,client.paths,client.OLD=normal,program.parent,release.paths,prior/'installed.json'
        client.install(737,738)
    current=game.read(normal/'installed.json')
    assert current['version']==738 and current['installed']
    assert all(game.digest(Path(current['target'])/k)==v for k,v in game.read(normal/'static.json')['hashes'].items())
    assert all(game.digest(Path(current['rollback'])/k)==v for k,v in old['hashes'].items())

if __name__=='__main__':
    observe_stop_request()
    for arg in sys.argv[1:]:
        if arg=='stage': stage()
        elif arg=='approve': approve()
        elif arg=='install': install()
        else: photograph(int(arg))

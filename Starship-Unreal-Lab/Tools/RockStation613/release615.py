"""Stage only the accepted cavern and the photo surface for the ordinary desktop candidate."""
import os
import shutil
import sys
from pathlib import Path
lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools'))
from Workflow.builds import load,write
e=lab/'Automation/Evidence'
out=e/'Cavern615'
assets=out/'assets'
normal=out/'normal'
previous=e/'OreBin611/normal'

def plan_release():
    from Workflow import plan
    from RockStation613.desktop_capture import states
    normal.mkdir(exist_ok=True)
    baseline=previous/'static.json'
    old=load(baseline)['sourceHashes'];now=plan.source_hashes()
    changes=[(plan.SOURCE/k).as_posix() for k in sorted(set(now)|set(old)) if now.get(k)!=old.get(k)]
    assert len(changes)==6 and all('Wayfarer' in f for f in changes)
    files=[*changes,(out/'assembly-candidate.json').relative_to(lab).as_posix(),
        *[(assets/n).relative_to(lab).as_posix() for n in load(assets/'verified.json')['assets']],
        'Tools/RockStation613/desktop_capture.py','Tools/RockStation613/release615.py','Tools/RockStation613/release_asset.py',
        'Tools/Session370/capture.py','Tools/UI298/release.py','Tools/Workflow/plan.py']
    p=plan.create(files,task='MAIN615',publish=True,impacts=['visual','navigation'],baseline=baseline,
            scope_review='Mount the previously flown expanded cavern with the photo material, gate-side cuts and local light. Compare approach and berth through a return voyage including manual stop/resume. No save or transaction formats change.')
    assert not p['fullRegression'] and 'flight-handoff' in p['requiredChecks'],p['impacts']
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])

def ordinary():
    sys.path.insert(0,str(lab/'Tools/UI298'))
    import release
    release.OUT=normal
    release.DEST=lab/'Builds/Wayfarer-Playable-615'
    return release

def stage():
    from candidate_review import game, observe_stop_request
    from launch_channel import folder
    from Workflow.resource_budget import reserve
    observe_stop_request()
    assets.mkdir(exist_ok=True,parents=True)
    identity=game.read(e/'RockStation614/forecourt/mounted/original.json')
    live=Path(identity['path'])
    assert live.resolve().is_relative_to(game.host/'Content') and game.digest(live)==identity['sha']
    baseline=assets/'original-mesh.uasset'
    if not baseline.exists():shutil.copy2(live,baseline)
    assert game.digest(baseline)==identity['sha']
    game.guard.idle(game.host)
    try:
        for phase in ('bind','reopen'):
            script=Path(__file__).with_name('release_asset.py')
            args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS]
            env=dict(os.environ,WF_CAVERN613_LAB=str(game.lab),WF_CAVERN_PHASE=phase,WAYFARER_COMMANDLET='1')
            with reserve('texture'):game.run_tool(args,game.host,phase,assets,env)
        record=game.read(assets/'reopen.json')
        assert record==game.read(assets/'bind.json')
        hashes={}
        photo=game.read(e/'RockStation614/surface-review.json')
        for path in record['paths']:
            rel=Path('Content')/(path.removeprefix('/Game/')+'.uasset')
            src=game.host/rel
            if path in photo['nativeAssets']:assert game.digest(src)==photo['nativeAssets'][path]['sha256']
            dest=assets/rel;dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(src,dest);hashes[rel.as_posix()]=game.digest(dest)
    finally:
        if game.digest(live)!=identity['sha']:shutil.copy2(baseline,live)
    assert game.digest(live)==identity['sha']
    assembly=out/'assembly-candidate.json'
    shipped=game.read(previous/'packaged-world/review.json')['actual']
    assert game.digest(Path(shipped['path']))==shipped['sha256']==game.digest(game.lab/'Content/World428/Data/assembly.json')
    shutil.copy2(folder/'bundle/assembly.json',assembly)
    old={r['id']:r for r in game.read(Path(shipped['path']))['pieces']}
    new={r['id']:r for r in game.read(assembly)['pieces']}
    assert old.keys()-new.keys()=={'belt_mine/%03d'%n for n in range(13,19)} and not new.keys()-old.keys()
    assert {k for k in new if new[k]!=old[k]}=={'belt_mine/foundation574/rock00','belt_mine/006','belt_mine/007'}
    game.write(assets/'verified.json',dict(passed=True,hostRestored=True,assets=hashes,oldAssembly=shipped['sha256'],
           assemblySHA=game.digest(assembly),fbx=record['selectedFBX'],nativeProof=game.digest(assets/'reopen.json')))

if __name__=='__main__':
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='plan':plan_release()
    elif sys.argv[1]=='build':ordinary().build(615)

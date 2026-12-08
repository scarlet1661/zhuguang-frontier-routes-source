"""Stage the cooked whole mother rock and the calibrated berth flood on MAIN723."""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UI298'))
import release
from candidate_review import game, observe_stop_request
from Workflow import acceptance, plan
from mouth624_review import same_view
from whole_rock_berth_shadow import REGIONS, scaled
from PIL import Image
from statistics import median

lab = game.lab
evidence = lab/'Automation/Evidence'
world = evidence/'DriftCut719/whole-motherrock'
lamp = world/'berth-crane-light-6500'
rock = world/'private-import/d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35'
base = evidence/'RobotDispatch723/normal-r1'
out = evidence/'MotherRock724'
normal = out/'normal'
program = lab/'Builds/Wayfarer-Playable-724/Windows'
states = ('approach-far','approach-near','berth-wide','rear-underside')
seed = evidence/'BerthContact641/terminal/shipping/720/crew-seed.json'
read, write, digest = game.read, game.write, game.digest


def stage():
    old = read(base/'static.json')
    build = read(out/'build/build.json')
    binary = out/'build'/build['binary']
    assert build['hostRestored'] and build['ordinarySources'] and digest(binary)==build['sha256']
    native = read(rock/'reopen.json')
    assert native==read(rock/'import.json') and native['complexAsSimple']
    source = read(rock/'source.json')
    assert digest(Path(source['source']))==native['sourceSHA']==rock.name
    assert sum(s['triangles'] for s in native['sections'])==source['triangles']==14640
    bundle = rock/'voyage/bundle'
    layout = lab/'Content/World428/Data/assembly.json'
    updated = read(bundle/'assembly.json')
    if digest(layout)!=digest(bundle/'assembly.json'):
        assert digest(layout)==read(world/'single-component/review.json')['sourceAssemblySHA']
        original = read(layout)
        old_row, = [r for r in original['pieces'] if r['id']=='belt_mine/foundation574/rock00']
        assert old_row.pop('visualAsset')=='/Game/Inspection660/SM_MineRock_Foreground'
        old_row.update(asset=native['asset'],boundsUeCm=[[v*100 for v in end] for end in native['boundsSiteM']])
        assert original==updated
        pending=layout.with_suffix('.main724.tmp')
        shutil.copyfile(bundle/'assembly.json',pending)
        assert digest(layout)==read(world/'single-component/review.json')['sourceAssemblySHA']
        os.replace(pending,layout)
    mesh = Path('Content')/(native['asset'][6:]+'.uasset')
    dest_mesh = lab/mesh
    dest_mesh.parent.mkdir(exist_ok=True,parents=True)
    if not dest_mesh.exists(): shutil.copy2(game.host/mesh,dest_mesh)
    assert digest(dest_mesh)==digest(game.host/mesh)
    pins = read(base/'acceptance-plan.json')['options']['baseline_sources'].copy()
    delta = [k for k,v in build['sourceHashes'].items() if old['sourceHashes'].get(k)!=v]
    assert {Path(k).name for k in delta}=={'WayfarerOuterArt.cpp','WayfarerCavern613Audit.inl'}
    for k in delta: pins.pop(k,None)
    paths = [layout,mesh,*[plan.SOURCE/k for k in delta],Path(__file__),Path(game.__file__),lab/'Tools/Workflow/plan.py',lab/'Tools/Flight275/playable.py']
    p = plan.create(paths,task='MAIN724',publish=True,baseline=base/'static.json',baseline_sources=pins,surfaces=2,
                    scope_review='Replace only the mine foundation display and collision with the reopened P2 mesh. Calibrated mine-only flood. Audit-only rear camera. Validate approach, docking, departure and both hulls.')
    assert build['sourceHashes']==p['sourceHashes']
    normal.mkdir(exist_ok=True,parents=True)
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    lock=acceptance.freeze(normal,724)
    files={k:(Path(old['root'])/k,v) for k,v in old['hashes'].items()}
    guide='开始游玩.txt'
    original, sha = files[guide]
    assert digest(original)==sha and original.read_bytes().count(b'MAIN723')==1
    (normal/guide).write_bytes(original.read_bytes().replace(b'MAIN723',b'MAIN724'))
    files[guide]=(normal/guide,digest(normal/guide))
    files[game.exe.as_posix()]=(binary,build['sha256'])
    chunks=read(bundle/'files.json')
    assert set(chunks)=={'WholeMotherRock_7_P'+ext for ext in ('.pak','.utoc','.ucas')}
    for k,v in chunks.items(): files['WayfarerCandidate/Content/Paks/'+k]=(bundle/k,v)
    for k,(src,v) in files.items():
        assert digest(src)==v,k
        dst=program/k
        dst.parent.mkdir(exist_ok=True,parents=True)
        if not dst.exists(): os.link(src,dst)
        assert digest(dst)==v,k
    assert set(files)=={f.relative_to(program).as_posix() for f in program.rglob('*') if f.is_file()}
    write(normal/'static.json',dict(old,root=str(program),version=724,exe=str(program/game.exe),launcher=str(program/'逐光.exe'),
                                    hashes={k:v for k,(_,v) in files.items()},sourceHashes=p['sourceHashes']))
    write(normal/'plan.json',dict(version=724,testOnly=False,hostRestored=True,normalExecutableSHA=build['sha256'],acceptancePlanSHA256=lock['planSHA256']))
    write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],filesVerified=len(files)))
    sweep=read(rock/'rear-hull-clearance/hull-sweep.json')['cases']
    assert {(c['ship'],c['path']) for c in sweep}=={(s,t) for s in ('C03','K01') for t in ('through-channel','rear-roof','rear-shoulder')}
    for c in sweep:
        assert c['meshSHA']==rock.name and c['asset']==native['asset']
        if c['path']=='through-channel': assert c['travelToHitM'] is c['expectedM'] is None
        else: assert abs(c['travelToHitM']-c['expectedM'])<.01
    write(normal/'native.json',dict(passed=True,sourceHashes=p['sourceHashes'],hullCases=sweep,mesh=digest(dest_mesh)))
    print(p['requiredChecks'],flush=True)


def capture(h):
    folder=normal/'shipping'/str(h)
    if not (folder/'captures.json').exists():
        game.capture('RockRelease724',folder=folder,height=h,base_version=724,base_content_only=True,seed=seed,expected_rock_triangles=14640)
    phase=read(folder/'phase-108.json')
    m=phase['presentationMetrics']
    safety=read(folder/'client-safety.json')
    images=read(folder/'captures.json')
    assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed'] and not phase['osInput']
    assert not images['testOnly'] and safety['windows']==safety['endpoints']==safety['exitCode']==0
    assert images['clientSha256']==digest(program/game.exe) and digest(folder/'crew-seed.json')==digest(seed)
    assert all(m[k] for k in ('photoSurface','wallAtBerth','bridgeAtBerth','normalEntry','arrived','manualAndResume','outboundStarted'))
    assert m['reason']=='returned to hub' and m['berthRockTriangles']==14640 and m['berthRockPath']==read(rock/'reopen.json')['asset']+'.SM_MotherRock'
    assert set(images['images'])=={s+'.png' for s in states}
    assert all(digest(folder/k)==v for k,v in images['images'].items())
    pairs=read(rock/'review/pairs.json')['pairs']
    for state in ('approach-near','berth-wide','rear-underside'):
        ref=Path(pairs[f'{state}-{h}']['stock'])
        assert digest(ref)==pairs[f'{state}-{h}']['stockSHA']
        baseline=read(ref.parent/'phase-108.json')['presentationMetrics']['samples']
        same_view(next(s for s in baseline if s['file']==ref.name),next(s for s in m['samples'] if s['file']==state+'.png'))
    with Image.open(folder/'berth-wide.png') as im:
        gray=im.convert('L')
        measured={k:median(gray.crop(scaled(r,h)).tobytes()) for k,r in REGIONS.items()}
    reference=read(lamp/f'on-{h}/comparison.json')['medianOffOn'][1]
    assert all(abs(measured[k]-v)<4 for k,v in reference.items()),measured
    write(normal/f'client{h}.json',dict(passed=True,sha256=images['clientSha256'],resolution=[h*16//9,h],pid=None,output=str(folder),
          nativeWindows=0,osInput=False,personalSaveAccessed=False,normalEntry=m['normalEntry'],flightHandoff=m['manualAndResume'],testOnly=False,berthLuma=measured))
    print(h,measured,flush=True)


if __name__=='__main__':
    observe_stop_request()
    for step in sys.argv[1:]:
        if step=='stage': stage()
        else: capture(int(step))

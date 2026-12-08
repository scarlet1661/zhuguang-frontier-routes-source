"""Run matched rendered Shipping dispatches from the installed MAIN721 source baseline."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from statistics import median

here = Path(__file__).resolve().parent
lab = here.parents[1]
sys.path[:0] = [str(lab/'Tools/UI298'), str(lab/'Tools/RockStation613')]
import release
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve

base = lab/'Automation/Evidence/CoolingService721/normal'
out = lab/'Automation/Evidence/RobotDispatch722'
ground = 'WayfarerRuntime/Private/WayfarerRobotGround.cpp'
observer = 'WayfarerRuntime/Private/WayfarerCrew368Audit.inl'
src = lab/'Plugins/WayfarerRuntime/Source'
seed = lab/'Automation/Evidence/Crew368/shipping/720/crew368-state-105.json'


def inputs():
    baseline = game.read(base/'static.json')
    desktop = game.read(base/'installed.json')
    assert game.digest(Path(desktop['target'])/game.exe)==baseline['hashes'][game.exe.as_posix()]
    pins = {k:lab/v for k,v in game.read(base/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hashes = release.playable.candidate.hashes(lab)
    hashes.update({k:game.digest(v) for k,v in pins.items()})
    assert hashes==baseline['sourceHashes'], [k for k in hashes if hashes[k]!=baseline['sourceHashes'].get(k)]
    return pins,hashes


def prepare():
    pins,hashes=inputs()
    out.mkdir(parents=True,exist_ok=True)
    package=lab.parent/'交付包/Antigravity-逐光美术'
    original=pins.get(ground,src/ground).read_bytes()
    with tempfile.TemporaryDirectory(dir=out) as t:
        root=Path(t)
        target=root/'Plugins/WayfarerRuntime/Source'/ground
        target.parent.mkdir(parents=True)
        target.write_bytes(original.replace(b'\r\n',b'\n'))
        patches={}
        for number in (34,35,36):
            patch,=package.glob(f'{number}-*/*.patch')
            patches[patch.name]=game.digest(patch)
            subprocess.run(['git','apply','--no-index','--whitespace=nowarn','-'],input=patch.read_bytes().replace(b'\r\n',b'\n'),
                           cwd=root,env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(out)),check=True)
        candidate=target.read_bytes()
    if b'\r\n' in original:
        candidate=candidate.replace(b'\n',b'\r\n')
    (out/'WayfarerRobotGround.cpp').write_bytes(candidate)
    old=pins.get(observer,src/observer).read_text('utf-8')
    anchor='    static int Step=0,Warm=0;'
    assert old.count(anchor)==1
    (out/'WayfarerCrew368Audit.inl').write_text(old.replace(anchor,(here/'observe.inl').read_text('utf-8')+'\n'+anchor),'utf-8')
    game.write(out/'inputs.json',dict(patches=patches,groundBefore=hashes[ground],groundAfter=game.digest(out/'WayfarerRobotGround.cpp'),
               seedSHA=game.digest(seed),observerSHA=game.digest(out/'WayfarerCrew368Audit.inl')))


def client(side,height):
    pins,hashes=inputs()
    proof=game.read(out/'inputs.json')
    assert game.digest(seed)==proof['seedSHA'] and game.digest(out/'WayfarerCrew368Audit.inl')==proof['observerSHA']
    pins[observer]=out/'WayfarerCrew368Audit.inl'
    hashes[observer]=proof['observerSHA']
    if side=='after':
        pins[ground]=out/'WayfarerRobotGround.cpp'
        assert game.digest(pins[ground])==proof['groundAfter']
        hashes[ground]=proof['groundAfter']
    folder=out/side/hashes[observer][:12]/hashes[ground][:12]
    if not (folder/'build.json').exists():
        with reserve('build'):
            build(folder,721,isolated_sources=pins)
    compiled=game.read(folder/'build.json')
    binary=folder/compiled['binary']
    assert compiled['sourceHashes']==hashes and compiled['hostRestored'] and game.digest(binary)==compiled['sha256']
    run=folder/str(height)
    if not (run/'captures.json').exists():
        game.capture('RobotDispatch722',binary=binary,folder=run,height=height,seed=seed,base_version=721,base_content_only=True)
    frame=game.read(run/'phase-104.json')['presentationMetrics']
    assert frame['arrived'] and frame['dispatchFrameMs']>0 and frame['arrivalTicks']>0
    print(side,frame['dispatchFrameMs'],frame['dispatchSimulationMs'],frame['arrivalTicks'],run,flush=True)


def compare(height):
    proof=game.read(out/'inputs.json')
    rows={}
    for side,ground_key in [('before','groundBefore'),('after','groundAfter')]:
        folder=out/side/proof['observerSHA'][:12]/proof[ground_key][:12]
        run=folder/str(height)
        binary=game.read(folder/'build.json')
        snap=game.read(run/'phase-104.json')
        capture=game.read(run/'captures.json')
        safety=game.read(run/'client-safety.json')
        assert binary['sha256']==capture['clientSha256'] and game.digest(run/'crew-seed.json')==proof['seedSHA']
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0
        assert snap['passed'] and snap['actualPackagedClient'] and not any(snap[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
        m=snap['presentationMetrics']
        assert m['passed'] and m['normalEntry'] and m['arrived'] and m['arrivalTicks']>0
        assert [s['atStation'] for s in m['samples']]==[False,True]
        for sample in m['samples']:
            assert game.digest(run/sample['file'])==capture['images'][sample['file']]
        rows[side]=dict(renderIntervalMs=m['dispatchFrameMs'],simulationMs=m['dispatchSimulationMs'],clickMs=m['clickMs'],
                        precedingMedianMs=median(m['precedingFrameMs']),feet=m['feet'],arrivalTicks=m['arrivalTicks'],
                        phaseSHA=game.digest(run/'phase-104.json'),run=str(run))
    old,new=rows['before'],rows['after']
    assert (old['feet'],old['arrivalTicks'])==(new['feet'],new['arrivalTicks'])
    build_dirs=[Path(rows[s]['run']).parent for s in ('before','after')]
    left,right=[game.read(d/'build.json')['sourceHashes'] for d in build_dirs]
    assert left.keys()==right.keys() and {k for k in left if left[k]!=right[k]}=={ground}
    saved=old['renderIntervalMs']-new['renderIntervalMs']
    result=dict(seedSHA=proof['seedSHA'],results=rows,frameSavedMs=saved,
                improvement=saved>max(old['precedingMedianMs'],new['precedingMedianMs']) and new['simulationMs']<old['simulationMs'])
    game.write(out/f'comparison-{height}.json',result)
    print(result)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','before','after','compare'])
    parser.add_argument('--height',type=int,choices=[720,1080],default=720)
    args=parser.parse_args()
    observe_stop_request()
    if args.action=='prepare':prepare()
    elif args.action=='compare':compare(args.height)
    else:client(args.action,args.height)

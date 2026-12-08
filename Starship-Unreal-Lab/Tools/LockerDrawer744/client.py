"""Build the ordinary drawer client and package it over the verified MAIN742 files."""
import os
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
T=LAB/'Tools'
sys.path[:0]=[str(T/'UI298'),str(T/'RockStation613'),str(T)]
import release
from candidate_review import game,observe_stop_request
from beacon_distance671 import build
from Workflow import acceptance,plan
from Workflow.resource_budget import reserve

from revision import BASE, CONTAINER, DISPLAY, KEY, OUT, PREVIOUS, VERSION, WORKTOP
NORMAL=OUT/('normal-r1' if DISPLAY else 'normal')
CAPTURE_ROOT=OUT/'normal'
SOURCE=LAB/'Plugins/WayfarerRuntime/Source'
PROGRAM=LAB/f'Builds/Wayfarer-Playable-{VERSION}/Windows'
CHANGED={'WayfarerPumpCorePresentation.cpp','WayfarerPumpCore737Audit.inl'}
if not WORKTOP: CHANGED.add('WayfarerCabinPresentation.h')
if DISPLAY: CHANGED.update(('WayfarerGameRuntime.cpp','WayfarerView.cpp','WayfarerInteraction.cpp','WayfarerPackageAudit.cpp'))
SHOTS=('locker-closed','locker-open-stock','locker-open-issued')
read,write,sha=game.read,game.write,game.digest


def pins():
    old=read(BASE/'static.json')['sourceHashes']
    refs=read(OUT.parent/'RobotDispatch729/normal/acceptance-plan.json')['options']['baseline_sources']
    pinned={}
    for key,digest in old.items():
        if Path(key).name in CHANGED or sha(SOURCE/key)==digest: continue
        assert sha(LAB/refs[key])==digest,key
        pinned[key]=refs[key]
    return pinned


def compile_client():
    dest=OUT/'shipping-build'
    documents=pins()
    with reserve('build'):
        build(dest,PREVIOUS,isolated_sources={k:LAB/v for k,v in documents.items()})
    record=read(dest/'build.json')
    old=read(BASE/'static.json')['sourceHashes']
    assert {Path(k).name for k,v in record['sourceHashes'].items() if old.get(k)!=v}==CHANGED


def stage():
    old=read(BASE/'static.json')
    built=read(OUT/'shipping-build/build.json')
    assert old['version']==PREVIOUS and old['passed'] and not old['testOnly']
    assert built['hostRestored'] and built['baseContent']==PREVIOUS
    if not DISPLAY: assert read(OUT/'reopen.json')==read(OUT/'import.json')
    assets={} if DISPLAY else read(OUT/'native-assets.json')
    for name,digest in assets.items():
        assert name.startswith('Content/Wayfarer/PumpCore737/'+KEY+'/') and sha(OUT/'native'/name)==digest
    selected=[SOURCE/k for k in built['sourceHashes'] if Path(k).name in CHANGED]
    scripts=('client.py','publish.py','revision.py') if DISPLAY else ('assets.py','native.py','model.py','client.py','publish.py','revision.py')
    selected += [T/'LockerDrawer744'/n for n in scripts]
    if DISPLAY: selected.append(T/'PumpCore737/native_check.py')
    if WORKTOP: selected.append(T/KEY/'worktop.py')
    selected += [Path(game.__file__),Path(release.playable.__file__)]
    # These are new, private native meshes and materials. The original shelf,
    # station interaction and world collision assets are in the baseline manifest.
    selected += [OUT/'native'/k for k in assets]
    NORMAL.mkdir(parents=True,exist_ok=True)
    scope=plan.create(selected,task=f'MAIN{VERSION}',publish=True,baseline=BASE/'static.json',
                      baseline_sources=pins(),surfaces=1,
                      scope_review=('C-02 drawer glass is an additional local E target. Check real inventory, refusal, retry and persisted issue through the ordinary repair action. All cooked assets come from MAIN745.' if DISPLAY else
                      'K-01 equipment locker tabletop and sliding display. Stock at rest, opened before and after issuing the original C-02. Compare the original camera poses; retain stock, glides and flex behaviour.'))
    assert built['sourceHashes']==scope['sourceHashes']
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in SHOTS])
    lock=acceptance.freeze(NORMAL,VERSION)
    program_inputs={n:(Path(old['root'])/n,d) for n,d in old['hashes'].items()}
    guide='开始游玩.txt'
    data=program_inputs[guide][0].read_bytes()
    old_label=f'MAIN{PREVIOUS}'.encode()
    assert data.count(old_label)==1
    (NORMAL/guide).write_bytes(data.replace(old_label,f'MAIN{VERSION}'.encode()))
    program_inputs[guide]=(NORMAL/guide,sha(NORMAL/guide))
    binary=OUT/'shipping-build'/built['binary']
    program_inputs[game.exe.as_posix()]=(binary,built['sha256'])
    bundle={} if DISPLAY else read(OUT/'bundle/files.json')
    if not DISPLAY: assert set(bundle)=={CONTAINER+s for s in ('.pak','.utoc','.ucas')}
    program_inputs.update({'WayfarerCandidate/Content/Paks/'+n:(OUT/'bundle'/n,d) for n,d in bundle.items()})
    for name,(src,digest) in program_inputs.items():
        dst=PROGRAM/name
        assert dst.resolve().is_relative_to(PROGRAM.resolve()) and not dst.is_symlink()
        assert not {'saved','playerdata','userdir'}&{s.lower() for s in dst.parts}
        if not dst.exists():
            dst.parent.mkdir(exist_ok=True,parents=True)
            os.link(src,dst)
        assert sha(dst)==digest,name
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}==program_inputs.keys()
    write(NORMAL/'static.json',dict(old,version=VERSION,root=str(PROGRAM),exe=str(PROGRAM/game.exe),
          launcher=str(PROGRAM/'逐光.exe'),sourceHashes=built['sourceHashes'],hashes={n:d for n,(_,d) in program_inputs.items()}))
    write(NORMAL/'plan.json',dict(version=VERSION,testOnly=False,hostRestored=True,normalExecutableSHA=built['sha256'],
          acceptancePlanSHA256=lock['planSHA256'],cookManifestSHA256=sha((BASE.parent if DISPLAY else OUT)/'bundle/files.json')))
    print(scope['requiredChecks'],flush=True)


def photograph(h):
    dest=CAPTURE_ROOT/'shipping'/str(h)
    if (dest/'captures.json').is_file(): return
    seed=BASE/'shipping'/str(h)/'crew-seed.json'
    game.capture('LockerDisplay746' if DISPLAY else 'LockerDrawer744',base_version=VERSION,base_content_only=True,folder=dest,
                 height=h,seed=seed,fixed_step=True)


if __name__=='__main__':
    observe_stop_request()
    for action in sys.argv[1:]:
        if action=='build': compile_client()
        elif action=='stage': stage()
        elif DISPLAY and action=='reload':
            game.capture('LockerDisplay746Restore',base_version=VERSION,base_content_only=True,folder=CAPTURE_ROOT/'reload',
                         height=720,seed=CAPTURE_ROOT/'shipping/720/campaign-unreal.json',fixed_step=True)
        elif action in ('720','1080'): photograph(int(action))
        else: raise ValueError(action)

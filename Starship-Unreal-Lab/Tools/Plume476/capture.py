"""Fixed P10 appearance candidate; existing GP008 cook, no production/source installation."""
import argparse
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
L = H.parents[1]
E = L/'Automation/Evidence/Plume476'
S = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE = Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
BASE = L/'Automation/Evidence/Cold474/normal/static.json'
BASE_SHA = '1130568bd3f6382c8cb32a0a89832ede77480a4f6b75e1db8d6ac6120a0f761e'
P = L/'Tools/Plume475'
PROBE = H/'visual.inl'
SHOTS = ['rear-oblique-off','rear-oblique-full','rear-full']

def load(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

# Reuse the existing data hashing, source inventory and isolated seed helpers.
prior=load('plume476_existing',L/'Tools/Vessel471/capture.py')
read,sha,write,sources=prior.read,prior.sha,prior.write,prior.sources
seed=prior.native_identity

def baseline():
    r=read(BASE)
    assert r['passed'] and not r['testOnly'] and r['version']==474
    assert Path(r['root']).resolve()==(L/'Builds/Wayfarer-Playable-474/Windows').resolve()
    assert r['hashes'][EXE.as_posix()]==BASE_SHA
    return r

def inputs():
    baseline();overlay=read(P/'overlay.json')
    for f in overlay['files']:
        assert sha(L/S/f['path'])==f['productionSHA256'],'Production changed; review new baseline'
        assert sha(P/'candidate'/f['path'])==f['candidateSHA256'],'Native-accepted overlay changed'
    return dict(task='MAIN476',testOnly=True,baseStatic=sha(BASE),probe=sha(PROBE),
        overlay=sha(P/'overlay.json'),driver=sha(Path(__file__)),seed=sha(seed()),
        author=overlay['packageSha256sums'],production=sources(),captureBudgetPerResolution=3)

def edit_source(name,raw):
    if name=='WayfarerTerminal372Audit.inl':return PROBE.read_bytes()
    if name=='WayfarerPackageAudit.cpp':
        first,rest=raw.split(b'\n',1)
        return first+b'\n#include "Camera/PlayerCameraManager.h"\n#include "Engine/LocalPlayer.h"\n#include "SceneView.h"\n'+rest
    rows=[f for f in read(P/'overlay.json')['files'] if Path(f['path']).name==name]
    assert len(rows)==1
    return (P/'candidate'/rows[0]['path']).read_bytes()

def build():
    identity=inputs();out=E/'shipping';out.mkdir(parents=True,exist_ok=True)
    assert not (out/'build.json').exists(),'Existing immutable candidate; reuse it'
    write(E/'inputs.json',identity)
    sys.path.insert(0,str(L/'Tools/World278'));sys.path.insert(0,str(L/'Tools/Patrol334'))
    import flight_audit as builder
    builder.OUT=out
    previous=sys.modules.get('native')
    try:
        sys.modules['native']=load('plume476_host',L/'Tools/World279/native.py')
        builder.build(prepare=inputs,audit=L/S/'Private/WayfarerPatch323Audit.inl',
            marker='plume476 isolated docked C03 fixture only',edit_source=edit_source,
            edit_names={Path(f['path']).name for f in read(P/'overlay.json')['files']}|
                {'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp'})
    finally:
        if previous is None:sys.modules.pop('native',None)
        else:sys.modules['native']=previous
    assert inputs()==identity

def accepted(result,digest,height):
    if not (result/'status.json').is_file():return False
    r=read(result/'status.json')
    if not (r['passed'] and r['testOnly'] and r['sha256']==digest and r['height']==height and
            r['pid'] is None and r['nativeWindows']==0 and not r['osInput'] and not r['personalSaveAccessed']):return False
    assert r['inputsSha256']==sha(E/'inputs.json') and r['phases']==[108]
    q=read(result/'phase-108.json');v=q['presentationMetrics']
    assert q['passed'] and q['actualPackagedClient'] and not q['nativeWindow'] and not q['personalSaveAccessed']
    assert v['passed'] and v['testOnly'] and v['engineComparison'] and v['restored'] and not v['productionInstalled']
    assert [s['file'] for s in v['samples']]==[n+'.png' for n in SHOTS]
    before,after,rear=v['samples']
    assert [s['output'] for s in v['samples']]==[0,1,1]
    for key in ('camera','rotation','fov','exposure'):assert before[key]==after[key]
    images=read(result/'originals.json');assert set(images)=={n+'.png' for n in SHOTS}
    assert all(sha(result/n)==digest for n,digest in images.items())
    return True

def gate():
    prior.OUT=E
    return prior.gate()

def capture(height):
    assert height in (720,1080)
    assert inputs()==read(E/'inputs.json'),'Inputs changed after compilation'
    out=E/'shipping';compiled=read(out/'build.json');binary=out/EXE.name
    assert compiled['testOnly'] and compiled['hostRestored'] and not compiled['installed']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in compiled['productionSources'].items()}==sources()
    assert sha(binary)==compiled['sha']
    result=out/str(height)
    if (result/'status.json').exists():
        assert accepted(result,sha(binary),height),'Incomplete evidence retained: diagnose before retry'
        return read(result/'status.json')
    runner,g=gate()
    if not g['eligibleForSustainedGate']:return dict(deferred=True,reason='User game or GPU busy; no client started')
    result.mkdir(parents=True,exist_ok=True)
    guard=runner.guard
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    runner.gate.low_load(result)
    static=baseline();root=Path(static['root']);ident=uuid.uuid4().hex
    state=dict(task='MAIN476',passed=False,testOnly=True,sha256=sha(binary),baseVersion=474,
        inputsSha256=sha(E/'inputs.json'),height=height,phases=[],pid=None,
        nativeWindows=0,osInput=False,personalSaveAccessed=False)
    samples=[]
    # Same bounded clone/guard/finally pattern as Vessel471; no asset overlay needed.
    with tempfile.TemporaryDirectory(prefix='Plume476-test-',dir=L/'Builds') as tmp:
        clone=Path(tmp).resolve()
        assert clone.parent==(L/'Builds').resolve() and clone.name.startswith('Plume476-test-') and not clone.is_symlink()
        for name,digest in static['hashes'].items():
            rel=Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'}&{p.lower() for p in rel.parts}
            if len(rel.parts)==1:continue
            a,b=root/rel,clone/rel;assert sha(a)==digest
            b.parent.mkdir(parents=True,exist_ok=True)
            if rel==EXE:shutil.copy2(binary,b)
            else:os.link(a,b)
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        config=fixture/'UserData/Saved/Config/Windows';config.mkdir(parents=True)
        (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
        shutil.copy2(seed(),fixture/'crew-seed.json')
        proc=None;reader=guard.GpuLoad()
        try:
            assert not guard.player_activity(guard.processes())
            args=[str(clone/EXE),'-WayfarerPackageAudit','-WayfarerAuditId='+ident,'-WayfarerAuditPhase=108',
                '-UserDir='+str(fixture/'UserData'),'-RenderOffScreen','-unattended','-nosplash','-nosound',
                '-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-windowed',
                '-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}']
            with (result/'phase-108.log').open('wb') as log:
                proc=subprocess.Popen(args,cwd=clone,creationflags=subprocess.CREATE_NO_WINDOW,
                    stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            state['pid']=proc.pid;write(result/'status.json',state)
            start=last=time.monotonic();busy=None
            while proc.poll() is None:
                assert not (L/'Automation/stop-shipping-acceptance').exists()
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0
                processes=guard.processes();guard.require_no_authorization(processes,result/'authorization-108.json',proc.pid)
                assert not guard.player_activity(processes,proc.pid),'User game resumed'
                assert not guard.endpoints(proc.pid),'Unexpected network listener'
                now=time.monotonic()
                if now-last>=1:
                    value=reader.sample(proc.pid);samples.append(value);last=now
                    busy=(now if busy is None else busy) if value['externalBusyPercent']>40 else None
                    assert busy is None or now-busy<15,'External GPU workload resumed'
                assert now-start<360,'Client timeout'
                time.sleep(.1)
            state['exitCode']=proc.returncode
            q=read(fixture/'phase-108.json');write(result/'phase-108.json',q)
            assert proc.returncode==0 and q['passed'],q['checks']
            state.update(passed=True,phases=[108])
        finally:
            if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=20)
            reader.close();state['pid']=None
            for p in fixture.iterdir():
                if p.is_file() and p.suffix in ('.png','.json'):shutil.copy2(p,result/p.name)
            for name in ('Logs','Crashes'):
                folder=fixture/'UserData/Saved'/name
                if folder.is_dir():shutil.copytree(folder,result/name,dirs_exist_ok=True)
            write(result/'gpu.json',samples)
            write(result/'originals.json',{p.name:sha(p) for p in result.glob('*.png')})
            write(result/'status.json',state)
    assert accepted(result,sha(binary),height)
    return state

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('plan','build','capture','gate'))
    p.add_argument('--height',type=int,choices=(720,1080),default=720);a=p.parse_args()
    if a.action=='build':build()
    elif a.action=='capture':print(json.dumps(capture(a.height),ensure_ascii=False))
    elif a.action=='gate':print(json.dumps(gate()[1],ensure_ascii=False))
    else:print(json.dumps(inputs(),ensure_ascii=False,indent=2))

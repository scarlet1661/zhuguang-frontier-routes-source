"""MAIN406 fixed exterior comparison. Reuses Review381 guards and the current MAIN411 cook.
No default launch; plan is read-only, build/capture require a frozen native preparation.
"""
import argparse
import ctypes
import hashlib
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
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / 'Automation/Evidence/Exterior420'
OUT = ROOT
DIGEST = None
WITH_JOINTS = False
SOURCE = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE = Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
SHOTS = {108: ['oblique-before','oblique-right','oblique-top']}
BUILD_DIR='shipping'
INPUT_FILE='audit-inputs.json'
PROBE = None
BASE_STATIC = LAB/'Automation/Evidence/Exterior416/normal/static.json'
BASE_EXE_SHA = 'fcc80b0cce61e78ae326758b5fbad9f35dbda40d0bd2a8c866236e8e2091326d'


def configure(digest, with_joints=False):
    global DIGEST, OUT, PROBE, WITH_JOINTS
    import re
    if not re.fullmatch(r'[0-9a-f]{64}',digest):
        raise ValueError('Full reviewed manifest SHA required')
    import bundle
    DIGEST=digest;WITH_JOINTS=with_joints;OUT=bundle.comparison_folder(digest,with_joints)
    PROBE=OUT/'WayfarerTerminal372Audit.inl'


def baseline(static=None):
    static=read(BASE_STATIC) if static is None else static
    root=Path(static['root']).resolve()
    assert root==(LAB/'Builds/Wayfarer-Playable-416/Windows').resolve()
    assert static['version']==416 and not static['testOnly'] and static['passed']
    assert static['hashes'][EXE.as_posix()]==BASE_EXE_SHA
    for name in static['hashes']:
        rel=Path(name)
        assert not rel.is_absolute() and '..' not in rel.parts
        assert not {'saved','playerdata','userdata'} & {p.lower() for p in rel.parts}
    return static


def inputs():
    import bundle
    native=bundle.identity(DIGEST,WITH_JOINTS)
    p=read(OUT/'comparison.json')
    assert p['testOnly'] and p['baselineVersion']==416 and p['captureBudgetPerResolution']==3
    assert [f['name'] for f in p['frames']]==SHOTS[108]
    assert p['candidateManifestSha256']==DIGEST and p['fixtureSha256']==sha(PROBE)
    assert p['nativeReceiptSha256']==sha(ROOT/'native/native-assets.json')
    assert p['nativeFiles']==native['files']
    if WITH_JOINTS:
        assert p['jointManifestSha256']==native['jointManifestSha256']
        assert p['jointReceiptSha256']==native['jointReceiptSha256']
    baseline()
    return dict(candidateManifestSha256=DIGEST,comparisonSha256=sha(OUT/'comparison.json'),
                sourceSha256=sha(PROBE),baseStaticSha256=sha(BASE_STATIC),
                driverSha256=sha(Path(__file__)),seedSha256=sha(native_identity()))


def container_files(data):
    assert data['testOnly'] and not data['installed'] and data['candidateManifestSha256']==DIGEST
    assert data['nativeReceiptSha256']==sha(ROOT/'native/native-assets.json')
    paths={Path(p):h for p,h in data['files'].items()}
    assert {p.name for p in paths}=={'Exterior420.utoc','Exterior420.ucas','Exterior420_P.pak'} and len(paths)==3
    # Check the fixed output boundary before opening any file listed by a receipt.
    import bundle
    expected=bundle.bundle_dir(DIGEST,WITH_JOINTS)
    assert all(p.parent.resolve()==expected.resolve() for p in paths)
    if WITH_JOINTS:
        native=bundle.identity(DIGEST,True)
        assert data['jointManifestSha256']==native['jointManifestSha256']
        assert data['jointReceiptSha256']==native['jointReceiptSha256']
    assert all(sha(p)==h for p,h in paths.items())
    return paths


def staged_container_name(name):
    # PakPlatformFile locates IoStore by changing the mounted pak's extension.
    # The source archive may keep its _P suffix, but all three staged stems must match.
    assert name in {'Exterior420.utoc','Exterior420.ucas','Exterior420_P.pak'}
    return 'Exterior420.pak' if name=='Exterior420_P.pak' else name



def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), 'utf-8')


def sources():
    return {p.relative_to(LAB/SOURCE).as_posix(): sha(p) for p in (LAB/SOURCE).rglob('*')
            if p.is_file() and p.suffix in ('.cpp', '.inl', '.h', '.cs')}


def native_identity():
    # Reuse the immutable synthetic checkpoint; do not rerun old crew/UI acceptance.
    seed=LAB/'Automation/Evidence/Crew368/shipping/720/crew368-state-107.json'
    assert sha(seed)=='f62970ae4326a6cc44b269447cfc0023ac45c5f8d8e8c1f35b208b53476c5d4a'
    data=read(seed)
    assert data['credits']==919 and data['ship_drive']['field_job']['phase']=='isolate'
    return seed

def edit_source(name,raw):
    if name=='WayfarerTerminal372Audit.inl':return PROBE.read_bytes()
    assert name=='WayfarerPackageAudit.cpp'
    first,rest=raw.split(b'\n',1)
    return first+b'\n'+b'#include "StaticMeshResources.h"\n#include "UObject/StrongObjectPtr.h"\n#include "HAL/IConsoleManager.h"\n#include "Camera/PlayerCameraManager.h"\n#include "Engine/LocalPlayer.h"\n#include "SceneView.h"\n'+rest


def build():
    identity=inputs()
    # Patrol334's reusable builder imports World278.shipping through World279.package.
    sys.path.insert(0,str(LAB/'Tools/World278'))
    sys.path.insert(0,str(LAB/'Tools/Patrol334'));import flight_audit as builder
    builder.OUT=OUT/BUILD_DIR;builder.OUT.mkdir(parents=True,exist_ok=True)
    assert not (builder.OUT/'build.json').exists()
    write(OUT/INPUT_FILE,identity)
    # Legacy World279.package uses an unqualified 'native' import. Keep our
    # Exterior406 validator separate, and restore the module alias afterwards.
    import bundle
    previous_native=sys.modules.get('native')
    try:
        sys.modules['native']=bundle.load_guard()
        builder.build(prepare=inputs,audit=LAB/SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit_source,marker='exterior406 isolated docked fixture only')
    finally:
        if previous_native is None:sys.modules.pop('native',None)
        else:sys.modules['native']=previous_native


def accepted(result, digest, height):
    if not (result/'status.json').is_file():
        return False
    r = read(result/'status.json')
    if not (r['passed'] and r['sha256']==digest and r['height']==height and r['phases']==list(SHOTS)
            and r['pid'] is None and r['nativeWindows']==0 and not r['osInput'] and not r['personalSaveAccessed']):
        return False
    if r.get('inputIdentitySha256') != sha(OUT/INPUT_FILE) or r.get('candidateManifestSha256') != DIGEST:
        return False
    images = read(result/'originals.json')
    assert set(images)=={n+'.png' for names in SHOTS.values() for n in names}
    report=read(result/'phase-108.json')
    assert report['passed'] and report['phase']==108 and report['actualPackagedClient']
    assert not report['nativeWindow'] and not report['personalSaveAccessed']
    p=report['presentationMetrics']
    assert p['passed'] and p['testOnly'] and p['engineComparison'] and p['restored'] and not p['productionInstalled']
    assert [s['file'] for s in p['samples']]==[n+'.png' for n in SHOTS[108]]
    assert not p['samples'][0]['candidate'] and all(s['candidate'] for s in p['samples'][1:])
    assert [s['variant'] for s in p['samples']]==[0,1,2]
    assert all(all(s[k]==p['samples'][0][k] for k in ('camera','rotation','fov','exposure','state')) for s in p['samples'])
    assert p['samples'][1]['bindings'][0]['active'].startswith('/Game/Exterior417/')
    assert p['samples'][2]['bindings'][0]['active'].startswith('/Game/Exterior420/')
    assert p['samples'][0]['exposure']==p['samples'][1]['exposure']
    assert p['samples'][0]['camera']==p['samples'][1]['camera']
    assert p['samples'][0]['rotation']==p['samples'][1]['rotation']
    assert p['samples'][0]['fov']==p['samples'][1]['fov']
    assert all(sha(result/n)==h for n,h in images.items())
    return True


def gate():
    sys.path.insert(0, str(LAB/'Tools/Playable273'))
    import verify as runner
    g = runner.guard
    players = g.player_activity(g.processes())
    reader = g.GpuLoad()
    try:
        time.sleep(1)
        gpu = reader.sample()
    finally:
        reader.close()
    state = dict(players=players, gpu=gpu, stop=(LAB/'Automation/stop-shipping-acceptance').exists())
    state['eligibleForSustainedGate'] = not players and not state['stop'] and gpu['externalBusyPercent'] <= 15
    write(OUT/'gpu-gate.json', state)
    return runner, state


def capture(height):
    assert height in (720, 1080)
    seed = native_identity()
    identity=read(OUT/INPUT_FILE)
    assert identity==inputs(), 'Preparation changed since compilation'
    compiled=read(OUT/BUILD_DIR/'build.json');binary=OUT/BUILD_DIR/EXE.name
    assert compiled['testOnly'] and compiled['hostRestored'] and not compiled['installed']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in compiled['productionSources'].items()}==sources()
    assert compiled['sha']==sha(binary)
    static=baseline();root=Path(static['root']).resolve();version=416
    import bundle
    containers=read(bundle.bundle_dir(DIGEST,WITH_JOINTS)/'manifest.json')
    container_files(containers)
    result=OUT/BUILD_DIR/str(height)
    if (result/'status.json').exists():
        prior = read(result/'status.json')
        assert accepted(result,sha(binary),height), 'Prior incomplete run retained for inspection'
        return prior
    runner, first_gate = gate()
    if not first_gate['eligibleForSustainedGate']:
        return dict(passed=False, deferred=True, reason='Player active or external GPU busy; no client launched')
    result.mkdir(parents=True, exist_ok=True)
    guard = runner.guard
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    runner.gate.low_load(result)  # Existing continuous 20-second <=15% gate.
    ident = uuid.uuid4().hex
    state = dict(task='MAIN420', nullRHI=False, testOnly=True, passed=False, sha256=sha(binary), baseVersion=version,
                 seedSha256=sha(seed),candidateManifestSha256=DIGEST,inputIdentitySha256=sha(OUT/INPUT_FILE), height=height, phases=[], pid=None,
                 nativeWindows=0, osInput=False, personalSaveAccessed=False)
    observations = []
    with tempfile.TemporaryDirectory(prefix='Exterior420-test-', dir=LAB/'Builds') as tmp:
        clone = Path(tmp).resolve()
        assert clone.parent == (LAB/'Builds').resolve() and clone.name.startswith('Exterior420-test-') and not clone.is_symlink()
        for name, digest in static['hashes'].items():
            rel = Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'} & {p.lower() for p in rel.parts}
            if len(rel.parts) == 1:
                continue
            a, b = root/rel, clone/rel
            assert sha(a) == digest
            b.parent.mkdir(parents=True, exist_ok=True)
            if rel == EXE:
                shutil.copy2(binary, b)
            else:
                os.link(a, b)
        for file,digest in containers['files'].items():
            path=Path(file)
            assert path.parent.resolve()==bundle.bundle_dir(DIGEST,WITH_JOINTS).resolve()
            assert path.name in {'Exterior420.utoc','Exterior420.ucas','Exterior420_P.pak'} and sha(path)==digest
            dest=clone/'WayfarerCandidate/Content/Paks'/staged_container_name(path.name)
            assert not dest.exists();shutil.copy2(path,dest)
        assert len(containers['files'])==3
        state['assetContainers']=containers['files']
        fixture = clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        config = fixture/'UserData/Saved/Config/Windows'
        config.mkdir(parents=True)
        (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=30\n', 'utf-8')
        shutil.copy2(seed, fixture/'crew-seed.json')
        state['fixture'] = str(fixture)
        proc = None
        reader = guard.GpuLoad()
        try:
            for phase, names in SHOTS.items():
                assert not guard.player_activity(guard.processes()), 'Player active; deferred'
                assert not (LAB/'Automation/stop-shipping-acceptance').exists(), 'Stop requested'
                args = [str(clone/EXE), '-WayfarerPackageAudit', '-WayfarerAuditId='+ident,
                        '-WayfarerAuditPhase='+str(phase), '-UserDir='+str(fixture/'UserData'),
                        '-RenderOffScreen', '-unattended', '-nosplash', '-nosound', '-NoAudio', '-NoLoadingScreen',
                        '-NoCrashDialog', '-NoEpicPortal', '-notraceserver', '-windowed', '-ForceRes',
                        f'-ResX={height*16//9}', f'-ResY={height}']
                with (result/f'phase-{phase}.log').open('wb') as log:
                    proc = subprocess.Popen(args, cwd=clone, creationflags=subprocess.CREATE_NO_WINDOW,
                                            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
                state['pid'] = proc.pid
                write(result/'status.json', state)
                start = last = time.monotonic()
                busy = None
                while proc.poll() is None:
                    assert not (LAB/'Automation/stop-shipping-acceptance').exists(), 'Stop requested'
                    assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid) == 0
                    snap = guard.processes()
                    guard.require_no_authorization(snap, result/f'authorization-{phase}.json', proc.pid)
                    assert not guard.player_activity(snap, proc.pid), 'Player active; deferred'
                    assert not guard.endpoints(proc.pid), 'Unexpected network endpoint'
                    now = time.monotonic()
                    if now-last >= 1:
                        value = reader.sample(proc.pid)
                        observations.append(value)
                        last = now
                        busy = (now if busy is None else busy) if value['externalBusyPercent'] > 40 else None
                        assert busy is None or now-busy < 15, 'External GPU workload resumed'
                    assert now-start < 360, 'Client timeout'
                    time.sleep(.1)
                state['exitCode']=proc.returncode
                report = read(fixture/f'phase-{phase}.json')
                write(result/f'phase-{phase}.json', report)
                assert proc.returncode == 0 and report['passed'], report['checks']
                assert report['actualPackagedClient'] and not report['nativeWindow'] and not report['personalSaveAccessed']
                samples = report['presentationMetrics']['samples']
                assert [s['file'] for s in samples] == [n+'.png' for n in names]
                state['phases'].append(phase)
                state['pid'] = None
                write(result/'status.json', state)
            state['passed'] = True
        finally:
            if proc is not None and proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=20)
            reader.close()
            state['pid'] = None
            # Preserve all unique screenshots and restart states before removing only this test clone.
            for item in fixture.iterdir():
                if item.is_file() and item.suffix in ('.png', '.json'):
                    shutil.copy2(item, result/item.name)
            saved=fixture/'UserData/Saved'
            for folder in ('Logs','Crashes'):
                if (saved/folder).is_dir():shutil.copytree(saved/folder,result/folder,dirs_exist_ok=True)
            write(result/'gpu.json', observations)
            write(result/'originals.json', {p.name:sha(p) for p in result.glob('*.png')})
            write(result/'status.json', state)
    assert accepted(result,sha(binary),height)
    return state


if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('plan','build','capture'))
    parser.add_argument('--sha',required=True)
    parser.add_argument('--height',type=int,choices=(720,1080),default=720)
    parser.add_argument('--with-joints',action='store_true')
    parser.add_argument('--allow-gpu',action='store_true',help='Only after user GPU scope is reopened; all existing gates still apply')
    args=parser.parse_args();configure(args.sha,args.with_joints)
    if args.action=='plan':print(json.dumps(inputs(),ensure_ascii=False,indent=2))
    elif args.action=='build':build()
    else:
        assert args.allow_gpu, 'This batch remains CPU-only until GPU scope is reopened'
        print(json.dumps(capture(args.height),ensure_ascii=False,indent=2))

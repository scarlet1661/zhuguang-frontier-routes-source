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
ROOT = LAB / 'Automation/Evidence/Vessel472'
OUT = LAB / 'Automation/Evidence/Cabin483/visual-r1'
DIGEST = 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'
WITH_JOINTS = False
SOURCE = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE = Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
SHOTS = {108: ['boarding-before','boarding-after','stowed-before','stowed-after','airlock-thin']}
BUILD_DIR='shipping'
INPUT_FILE='audit-inputs.json'
PROBE = LAB / 'Tools/Cabin481/boarding483r1.inl'
BASE_STATIC = LAB/'Automation/Evidence/Materials480/normal-r1/static.json'
BASE_EXE_SHA = '5524e3160062847c2b6c6594b538d7c189514249e4e7f38b4b42f56f7ece7725'


sys.path.append(str(LAB/'Tools/Vessel472'))



def baseline(static=None):
    static=read(BASE_STATIC) if static is None else static
    root=Path(static['root']).resolve()
    assert root==(LAB/'Builds/Wayfarer-Playable-480-r1/Windows').resolve()
    assert static['version']==480 and not static['testOnly'] and static['passed']
    assert static['hashes'][EXE.as_posix()]==BASE_EXE_SHA
    for name in static['hashes']:
        rel=Path(name)
        assert not rel.is_absolute() and '..' not in rel.parts
        assert not {'saved','playerdata','userdata'} & {p.lower() for p in rel.parts}
    return static


def inputs():
    overlay=read(LAB/'Tools/Cabin481/fixtures-overlay.json')
    for row in overlay['files']:
        assert sha(LAB/SOURCE/row['path'])==row['productionSHA256']
        assert sha(LAB/'Tools/Cabin481/fixtures-candidate'/row['path'])==row['candidateSHA256']
    native_result=read(LAB/'Automation/Evidence/Cabin482/runtime/native-current.json');assert native_result['passed']
    import bundle
    native=bundle.identity(DIGEST,WITH_JOINTS)
    p=read(OUT/'comparison.json')
    assert p['testOnly'] and p['baselineVersion']==480 and p['captureBudgetPerResolution']==5
    assert [f['name'] for f in p['frames']]==SHOTS[108]
    assert p['candidateManifestSha256']==DIGEST and p['fixtureSha256']==sha(PROBE)
    assert p['nativeReceiptSha256']==sha(ROOT/'native-r2/assets.json')
    assert p['nativeFiles']==native['files']
    if WITH_JOINTS:
        assert p['jointManifestSha256']==native['jointManifestSha256']
        assert p['jointReceiptSha256']==native['jointReceiptSha256']
    baseline()
    return dict(candidateManifestSha256=DIGEST,comparisonSha256=sha(OUT/'comparison.json'),
                sourceSha256=sha(PROBE),baseStaticSha256=sha(BASE_STATIC),
                driverSha256=sha(Path(__file__)),seedSha256=sha(native_identity()),overlaySHA256=sha(LAB/'Tools/Cabin481/fixtures-overlay.json'),
                boardingNativeSHA256=sha(LAB/'Automation/Evidence/Cabin483/native/assets.json'),bindingSHA256=sha(LAB/'Tools/Cabin481/binding483.json'),nativeSHA256=sha(Path(native_result['folder'])/'native.json'),extraContainerSHA256=sha(LAB/'Automation/Evidence/Cabin482/compare/bundle/manifest.json'))


def container_files(data):
    assert data['testOnly'] and not data['installed'] and data['candidateManifestSha256']==DIGEST
    assert data['nativeReceiptSha256']==sha(ROOT/'native-r2/assets.json')
    paths={Path(p):h for p,h in data['files'].items()}
    assert {p.name for p in paths}=={'Vessel472.utoc','Vessel472.ucas','Vessel472_P.pak'} and len(paths)==3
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
    assert name in {'Vessel472.utoc','Vessel472.ucas','Vessel472_P.pak'}
    return 'Vessel472.pak' if name=='Vessel472_P.pak' else name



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
    seed=LAB/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    assert read(seed)['flight']['dock']=='haven'
    return seed


def edit_source(name,raw):
    if name=='WayfarerTerminal372Audit.inl':return PROBE.read_bytes()
    if name in ('WayfarerVesselInterior.cpp','WayfarerCabinPresentation.cpp'):
        return (LAB/'Tools/Cabin481/fixtures-candidate/Private'/name).read_bytes()
    assert name=='WayfarerPackageAudit.cpp'
    anchor=b'    auto Store=FWayfarerSaveStore::Fixture(Directory);if(!Store){Error=TEXT("Fixture rejected.");return false;}'
    assert raw.count(anchor)==1
    raw=raw.replace(anchor,anchor+b'\n    if(Phase==108&&!FFileHelper::LoadFileToString(R.VesselBindingData,*(Directory/TEXT("c03-lights481.json")))){Error=TEXT("Missing isolated C03 lighting binding");return false;}')
    first,rest=raw.split(b'\n',1)
    return first+b'\n'+b'#include "StaticMeshResources.h"\n#include "Components/PointLightComponent.h"\n#include "UObject/StrongObjectPtr.h"\n#include "HAL/IConsoleManager.h"\n#include "Camera/PlayerCameraManager.h"\n#include "Engine/LocalPlayer.h"\n#include "SceneView.h"\n'+rest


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
            edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp','WayfarerVesselInterior.cpp','WayfarerCabinPresentation.cpp'},edit_source=edit_source,marker='exterior406 isolated docked fixture only')
    finally:
        if previous_native is None:sys.modules.pop('native',None)
        else:sys.modules['native']=previous_native


def shots(height):
    return {108: SHOTS[108][-1:]} if height==720 else SHOTS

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
    assert set(images)=={n+'.png' for names in shots(height).values() for n in names}
    report=read(result/'phase-108.json')
    assert report['passed'] and report['phase']==108 and report['actualPackagedClient']
    assert not report['nativeWindow'] and not report['personalSaveAccessed']
    p=report['presentationMetrics']
    assert p['passed'] and p['testOnly'] and p['engineComparison'] and p['restored'] and not p['productionInstalled']
    assert [s['file'] for s in p['samples']]==[n+'.png' for n in shots(height)[108]]
    for i in (() if height==720 else (0,2)):
        before,after=p['samples'][i:i+2]
        assert not before['candidate'] and after['candidate']
        for key in ('exposure','camera','rotation','fov','state'):assert before[key]==after[key]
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
    static=baseline();root=Path(static['root']).resolve();version=480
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
    state = dict(task='MAIN481', nullRHI=False, testOnly=True, passed=False, sha256=sha(binary), baseVersion=version,
                 seedSha256=sha(seed),candidateManifestSha256=DIGEST,inputIdentitySha256=sha(OUT/INPUT_FILE), height=height, phases=[], pid=None,
                 nativeWindows=0, osInput=False, personalSaveAccessed=False)
    observations = []
    with tempfile.TemporaryDirectory(prefix='Vessel472-test-', dir=LAB/'Builds') as tmp:
        clone = Path(tmp).resolve()
        assert clone.parent == (LAB/'Builds').resolve() and clone.name.startswith('Vessel472-test-') and not clone.is_symlink()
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
            assert path.name in {'Vessel472.utoc','Vessel472.ucas','Vessel472_P.pak'} and sha(path)==digest
            dest=clone/'WayfarerCandidate/Content/Paks'/staged_container_name(path.name)
            assert not dest.exists();shutil.copy2(path,dest)
        assert len(containers['files'])==3
        state['assetContainers']=containers['files']
        import bundle482
        extra=read(LAB/'Automation/Evidence/Cabin482/compare/bundle/manifest.json')
        assert extra['testOnly'] and not extra['installed']
        bundle482.identity(bundle482.DIGEST)
        for file,digest in extra['files'].items():
            p=Path(file);assert p.parent.resolve()==(LAB/'Automation/Evidence/Cabin482/compare/bundle').resolve() and sha(p)==digest
            assert p.name in {'Cabin482.utoc','Cabin482.ucas','Cabin482_P.pak'}
            dest=clone/'WayfarerCandidate/Content/Paks'/p.name.replace('Cabin482_P.pak','Cabin482.pak')
            assert not dest.exists();shutil.copy2(p,dest)
        state['extraAssetContainers']=extra['files']
        import bundle483
        extra483=read(bundle483.bundle_dir(bundle483.DIGEST)/'manifest.json');bundle483.identity(bundle483.DIGEST)
        for file,digest in extra483['files'].items():
            p=Path(file);assert p.parent.resolve()==bundle483.bundle_dir(bundle483.DIGEST).resolve() and sha(p)==digest
            assert p.name in {'Cabin483.utoc','Cabin483.ucas','Cabin483_P.pak'}
            dest=clone/'WayfarerCandidate/Content/Paks'/p.name.replace('Cabin483_P.pak','Cabin483.pak');assert not dest.exists();shutil.copy2(p,dest)
        state['boardingContainers']=extra483['files']
        fixture = clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
        config = fixture/'UserData/Saved/Config/Windows'
        config.mkdir(parents=True)
        (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=30\n', 'utf-8')
        shutil.copy2(seed, fixture/'crew-seed.json')
        shutil.copy2(LAB/'Tools/Cabin481/binding483.json',fixture/'c03-lights481.json')
        state['fixture'] = str(fixture)
        proc = None
        reader = guard.GpuLoad()
        try:
            for phase, names in shots(height).items():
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
    p=argparse.ArgumentParser();p.add_argument('action',choices=('plan','build','capture','gate'));p.add_argument('--height',type=int,choices=(720,1080),default=720);a=p.parse_args()
    if a.action=='build':build()
    elif a.action=='capture':print(json.dumps(capture(a.height),ensure_ascii=False))
    elif a.action=='gate':print(json.dumps(gate()[1],ensure_ascii=False))
    else:print(json.dumps(inputs(),ensure_ascii=False))

"""Derived from Review374 capture guard; fixed material comparison, isolated Shipping only."""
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
OUT = LAB / 'Automation/Evidence/Review380'
SOURCE = Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
EXE = Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
SHOTS = {108: ['ore-parts-F12','water-food-F12','water-food-side-diagnostic']}
CPU=False
ASSET_OUT=OUT
ASSET_HOST=LAB/'Automation/Work/Cargo380Assets'
RESULT_LABEL='shipping-r2'

PROBE = LAB/'Tools/Review380/cargo.inl'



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
    import importlib.util
    spec=importlib.util.spec_from_file_location('crew368_prior_capture',LAB/'Tools/Crew368/capture.py')
    prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    # Historical synthetic checkpoint is immutable. Current production source
    # identity is checked against this new build below, not the old CPU run.
    assert prior.accepted(prior.OUT/'shipping/720',read(prior.OUT/'shipping/build.json')['sha'],720)
    seed=prior.OUT/'shipping/720/crew368-state-107.json'
    assert sha(seed)=='f62970ae4326a6cc44b269447cfc0023ac45c5f8d8e8c1f35b208b53476c5d4a'
    data=read(seed)
    assert data['credits']==919 and data['ship_drive']['field_job']['phase']=='isolate'
    return seed

def edit_source(name,raw):
    if name=='WayfarerTerminal372Audit.inl':return PROBE.read_bytes()
    assert name=='WayfarerCargoPresentation.cpp'
    src=raw.decode('utf-8-sig')
    code=Path(__file__).with_name('labels.inl').read_text('utf8')
    table=read(LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-002-cargo-labels/staging/data/uv-table.json')['cells']
    rows=[]
    for key,row in table.items():
        vals=','.join(format(float(v),'.10f')+'f' for v in row['uv'])
        rows.append('{TEXT("'+key+'"),'+vals+'}')
    code=code.replace('/* GENERATED_UV_ROWS */',','.join(rows))
    assert src.count('using namespace WFData;')==1
    src=src.replace('using namespace WFData;',code+'\nusing namespace WFData;')
    assert src.count('High=FMath::Max(High,Case.Position.Y+Case.Size.Y);')==1
    src=src.replace('High=FMath::Max(High,Case.Position.Y+Case.Size.Y);','WFLabels380::Add(Case,Parent);High=FMath::Max(High,Case.Position.Y+Case.Size.Y);')
    src=src.replace('C.Good+FString::FromInt(C.Units)','C.Good+TEXT(":")+C.ContentGood+TEXT(":")+C.ContentName+FString::FromInt(C.Units)')
    return src.encode('utf8')


def build():
    seed=native_identity()
    sys.path.insert(0,str(LAB/'Tools/Patrol334'));import flight_audit as builder
    builder.OUT=OUT/'shipping-r2';builder.OUT.mkdir(parents=True,exist_ok=True)
    assert not (builder.OUT/'build.json').exists()
    write(OUT/'audit-inputs-r2.json',dict(sourceSha256=sha(PROBE),seedSha256=sha(seed),driverSha256=sha(Path(__file__)),adapterSha256=sha(Path(__file__).with_name('labels.inl'))))
    builder.build(prepare=native_identity,audit=LAB/SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerTerminal372Audit.inl','WayfarerCargoPresentation.cpp'},edit_source=edit_source,marker='review380 isolated cargo labels')


def accepted(result, digest, height):
    if not (result/'status.json').is_file():
        return False
    r = read(result/'status.json')
    if not (r['passed'] and r['sha256']==digest and r['height']==height and r['phases']==list(SHOTS)
            and r['pid'] is None and r['nativeWindows']==0 and not r['osInput'] and not r['personalSaveAccessed']):
        return False
    images = read(result/'originals.json')
    assert set(images)=={n+'.png' for names in SHOTS.values() for n in names}
    previous = None
    for phase, names in SHOTS.items():
        report = read(result/f'phase-{phase}.json')
        assert report['passed'] and report['phase']==phase and report['actualPackagedClient']
        assert not report['nativeWindow'] and not report['personalSaveAccessed']
        p = report['presentationMetrics']
        assert [s['file'] for s in p['samples']]==[n+'.png' for n in names]
        if phase in (105,107,109):
            assert p['samples'][0]['firstScreen'] and p['samples'][0]['state']==previous
        previous = p['finalState']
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
    identity=read(OUT/'audit-inputs-r2.json')
    assert identity['sourceSha256']==sha(PROBE) and identity['seedSha256']==sha(seed)
    assert identity['adapterSha256']==sha(Path(__file__).with_name('labels.inl'))
    compiled=read(OUT/'shipping-r2/build.json');binary=OUT/'shipping-r2'/EXE.name
    assert compiled['testOnly'] and compiled['hostRestored'] and not compiled['installed']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in compiled['productionSources'].items()}==sources()
    assert compiled['sha']==sha(binary)
    static=read(LAB/'Automation/Evidence/Session372/normal/static.json')
    root=Path(static['root']).resolve();version=372
    assert root==(LAB/'Builds/Wayfarer-Playable-372/Windows').resolve() and static['version']==372 and not static['testOnly']
    result = OUT/(f'{RESULT_LABEL}/cpu' if CPU else f'{RESULT_LABEL}/{height}')
    if (result/'status.json').exists():
        prior = read(result/'status.json')
        assert accepted(result,sha(binary),height), 'Prior incomplete run retained for inspection'
        return prior
    runner, first_gate = gate()
    if not CPU and not first_gate['eligibleForSustainedGate']:
        return dict(passed=False, deferred=True, reason='Player active or external GPU busy; no client launched')
    result.mkdir(parents=True, exist_ok=True)
    guard = runner.guard
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    (None if CPU else runner.gate.low_load(result))  # Existing continuous 20-second <=15% gate.
    ident = uuid.uuid4().hex
    state = dict(task='MAIN380', nullRHI=CPU, testOnly=True, passed=False, sha256=sha(binary), baseVersion=version,
                 seedSha256=sha(seed), height=height, phases=[], pid=None,
                 nativeWindows=0, osInput=False, personalSaveAccessed=False)
    observations = []
    with tempfile.TemporaryDirectory(prefix='Review380-test-', dir=LAB/'Builds') as tmp:
        clone = Path(tmp).resolve()
        assert clone.parent == (LAB/'Builds').resolve() and clone.name.startswith('Review380-test-') and not clone.is_symlink()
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
        assets=read(ASSET_OUT/'cooked-assets.json')
        for src,digest in assets.items():
            src=Path(src);assert src.parent==(ASSET_HOST/'Saved/Cooked/Windows/HostProject/Content/Cargo380') and sha(src)==digest
        store=read(ASSET_OUT/'asset-iostore/manifest.json');assert store['testOnly'] and store['assets']==assets
        for file,digest in store['files'].items():
            p=Path(file);assert sha(p)==digest
            dst=clone/'WayfarerCandidate/Content/Paks'/p.name;assert not dst.exists();shutil.copy2(p,dst)
        pak=read(ASSET_OUT/'asset-pak/manifest.json');assert pak['assets']==assets and sha(Path(pak['file']))==pak['sha256']
        shutil.copy2(pak['file'],clone/'WayfarerCandidate/Content/Paks/Cargo380.pak')
        state['assetContainers']=store['files']
        state['cookedAssets']=assets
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
                if phase==106:
                    # Start the alternative from the same immutable synthetic job,
                    # never replace a user save or merge its result with phase 105.
                    for suffix in ('','.bak','.tmp','.lock'):
                        item=fixture/('campaign-unreal.json'+suffix)
                        if item.is_file(): item.unlink()

                assert not guard.player_activity(guard.processes()), 'Player active; deferred'
                assert not (LAB/'Automation/stop-shipping-acceptance').exists(), 'Stop requested'
                args = [str(clone/EXE), '-WayfarerPackageAudit', '-WayfarerAuditId='+ident,
                        '-WayfarerAuditPhase='+str(phase), '-UserDir='+str(fixture/'UserData'),
                        '-RenderOffScreen', '-unattended', '-nosplash', '-nosound', '-NoAudio', '-NoLoadingScreen',
                        '-NoCrashDialog', '-NoEpicPortal', '-notraceserver', '-windowed', '-ForceRes',
                        f'-ResX={height*16//9}', f'-ResY={height}']
                if CPU: args.extend(['-nullrhi','-WayfarerCargo380CPU'])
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
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('gate', 'build', 'capture','cpu'))
    p.add_argument('--height', type=int, choices=(720, 1080), default=720)
    a = p.parse_args()
    if a.action == 'build':
        build()
    elif a.action == 'gate':
        print(json.dumps(gate()[1], ensure_ascii=False))
    else:
        if a.action=='cpu':CPU=True;SHOTS={108:[]}
        print(json.dumps(capture(a.height), ensure_ascii=False))

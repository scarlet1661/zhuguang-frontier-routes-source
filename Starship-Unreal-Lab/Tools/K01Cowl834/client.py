"""Compare the closed aft-shroud joints with MAIN833 on the ordinary Kestrel path."""
import argparse
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB/'Tools'))
from K01Cowl833.client import (
    EVIDENCE, NORMAL, SEED, background_scope, exterior, game, observe, packet,
    prepare_playable, use_host_shell,
)

PREV = EVIDENCE / 'K01Cowl833'
OUT = EVIDENCE / 'K01Cowl834'
BASE = PREV / 'assets/3b53afa9fb52/mounted'
WIDE = ['stern-whole.png', 'haven-glass.png']
DETAIL = 'joint-grazing.png'


def build():
    from Build516.benchmark import H
    base = PREV / 'observer'
    folder = OUT / 'observer'
    folder.mkdir(parents=True, exist_ok=True)
    hashes = game.read(base/'build.json')['sourceHashes'].copy()
    options = game.read(NORMAL/'acceptance-plan.json')['options']
    pins = {k:LAB/v for k,v in options['baseline_sources'].items()}
    present = 'WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    for key in (present, observe.OWNER):
        pins[key] = base / Path(key).name
    src = LAB / 'Plugins/WayfarerRuntime/Source'
    assert all(game.digest(pins.get(k,src/k)) == v for k,v in hashes.items())

    def pin(key, substitutions):
        code = pins[key].read_text('utf8')
        for old, new in substitutions:
            assert code.count(old) == 1, old
            code = code.replace(old, new)
        dest = folder / Path(key).name
        raw = code.encode('utf8')
        if not dest.exists() or dest.read_bytes() != raw:
            dest.write_bytes(raw)
        pins[key], hashes[key] = dest, game.digest(dest)

    pin(present, [
        ('const FString CowlPath = TEXT("/Game/K01Cowl833/Meshes/") + Id;',
         'const FString JointPath = TEXT("/Game/K01Cowl834/Meshes/") + Id;\n'
         '            const FString CowlPath = FPackageName::DoesPackageExist(JointPath) ? JointPath : TEXT("/Game/K01Cowl833/Meshes/") + Id;'),
    ])
    pin(observe.OWNER, [
        ('const bool Boarding=Step==1;',
         'static const bool RevisedJoint=FPackageName::DoesPackageExist(TEXT("/Game/K01Cowl834/Meshes/part_02484"));\n'
         '        int32 ViewWidth=0,ViewHeight=0; PC->GetViewportSize(ViewWidth,ViewHeight);\n'
         '        const bool Close = !RevisedJoint || Step==2;\n'
         '        const bool Boarding = !Close && Step==1;'),
        ('const FVector Eye=Boarding ?', 'const FVector Eye=Close ? FVector(-1430,1260,37) : Boarding ?'),
        ('const FVector Aim(-87.6000028336739,42.01416347560257,123.39310599491);',
         'const FVector Aim=Close ? FVector(-1004,608,100) : FVector(-87.6000028336739,42.01416347560257,123.39310599491);'),
        ('const float HFov=Boarding ?', 'const float HFov=Close ? 55.f : Boarding ?'),
        ('Candidate=C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/K01Nozzle832/")) || C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/K01Cowl833/"));',
         'Candidate=RevisedJoint;'),
        ('Name=Boarding?TEXT("haven-glass.png"):TEXT("stern-whole.png");',
         'Name=Close ? TEXT("joint-grazing.png") : Boarding ? TEXT("haven-glass.png") : TEXT("stern-whole.png");'),
        ('if (++Step==2 || !Candidate)', 'if (++Step==(ViewHeight>=1080 ? 3 : 2) || !Candidate)'),
    ])
    record = folder/'build.json'
    if not record.exists() or game.read(record)['sourceHashes'] != hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve('build'):
            observe.build(folder,809,isolated_sources=pins)
    report = game.read(record)
    exe = folder / report['binary']
    assert report['hostRestored'] and report['sourceHashes'] == hashes and game.digest(exe) == report['sha256']
    return exe


def mounted(assets):
    assert game.digest(BASE/'files.json') == game.read(PREV/'playable.json')['bundleSha256']
    return packet(BASE, assets/'bundle', assets/'mounted') if assets else BASE


def shoot(assets, height):
    binary = build()
    overlay = mounted(assets)
    old = PREV/'shipping/after'/str(height)
    refs = game.read(old/'captures.json')
    base_inputs = game.read(old/'inputs.json')
    assert base_inputs['mountedSHA256'] == game.digest(BASE/'files.json')
    for name, value in refs['images'].items():
        assert value == game.digest(old/name)
    samples = {s['file']:s for s in refs['samples']}
    if assets and height == 1080:
        close = OUT/'shipping/before/1080'
        close_refs = game.read(close/'captures.json')
        assert close_refs['images'][DETAIL] == game.digest(close/DETAIL)
        assert game.read(close/'inputs.json')['mountedSHA256'] == base_inputs['mountedSHA256']
        samples[DETAIL] = close_refs['samples'][0]
    native = game.read(assets/'reopen.json') if assets else {}
    if assets:
        assert 'part_02484' in native and set(native) <= {'part_02484','part_02478','part_02479'}
        assert native == game.read(assets/'import.json')
    frames = WIDE+([DETAIL] if height == 1080 else []) if assets else [DETAIL]
    folder = OUT/'shipping'/('after' if assets else 'before')/str(height)
    pins = dict(mountedSHA256=game.digest(overlay/'files.json'),baseline=str(old),
                baselineImages=dict(refs['images']),
                seedSHA256=game.digest(SEED))
    if assets and height == 1080:
        pins['baselineImages'][DETAIL] = close_refs['images'][DETAIL]
    assert pins['seedSHA256'] == base_inputs['seedSHA256']

    def check(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']] == frames
        for shot in metrics['samples']:
            name = shot['file']
            baseline = samples[name] if name in samples else samples['haven-glass.png']
            if name == DETAIL and not assets:
                assert shot['camera'] == 'X=-1430.000 Y=1260.000 Z=37.000' and shot['fov'] == 55
                assert shot['exposure'] == baseline['exposure'] and shot['external']
            else:
                assert all(shot[k] == baseline[k] for k in ('file','camera','rotation','fov','external','exposure'))
            assert (shot['vpWidth'], shot['vpHeight']) == (height*16//9,height)
            parts, oldparts = shot['meshParts'], baseline['meshParts']
            assert parts.keys() == oldparts.keys()
            for name, item in parts.items():
                if name not in native:
                    assert item == oldparts[name], name
                    continue
                assert item['mesh'] == f'/Game/K01Cowl834/Meshes/{name}.{name}'
                assert item['visible'] and item['collision'] == 0 and item['triangles'] == native[name]['triangles']
                assert {s:v.rsplit('.',1)[0] for s,v in item['materials'].items()} == native[name]['bindings']
                assert all(item[k] == oldparts[name][k] for k in ('location','rotation','scale'))

    if not (folder/'captures.json').is_file():
        exterior.observe_stop_request()
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=overlay,seed=SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=frames,distribution_check=check)
        game.write(folder/'inputs.json',pins)
    assert game.read(folder/'inputs.json') == pins
    phase = game.read(folder/'phase-110.json')
    check(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    safe = game.read(folder/'client-safety.json')
    assert safe['exitCode'] == safe['windows'] == safe['endpoints'] == 0
    images = game.read(folder/'captures.json')
    assert images['clientSha256'] == game.digest(binary)
    assert all(game.digest(folder/k) == h for k,h in images['images'].items())
    print(folder,flush=True)


def playable(assets):
    prior = game.read(PREV/'playable.json')
    previous = Path(prior['launcher'])
    assert game.digest(previous) == prior['launcherSha256']
    prepare_playable(build(),output=OUT,build_name='K01-Cowl-834-'+assets.name,
                     release_manifest=NORMAL/'static.json',overlay=mounted(assets))
    path = OUT/'playable.json'
    data = game.read(path)
    launch = Path(data['workingDirectory'])/previous.name
    if not launch.exists():
        shutil.copy2(previous,launch)
    assert game.digest(launch) == prior['launcherSha256']
    save = Path(data['isolatedSave'])
    assert save.is_relative_to(launch.parent) and save.stat().st_nlink == 1
    game.write(path,dict(data,launcher=str(launch),launcherSha256=prior['launcherSha256'],installedOnDesktop=False))
    print(launch,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('before','after','playable','finish'))
    parser.add_argument('assets', nargs='?', type=Path)
    parser.add_argument('--height', choices=(720,1080), type=int)
    args = parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='K01 MAIN834 aft joint comparison'):
        if args.mode == 'before':
            shoot(None,1080)
        else:
            assets = args.assets.resolve(strict=True)
            if args.mode in ('after','finish'):
                for h in ([args.height] if args.height else (1080,720)):
                    shoot(assets,h)
            if args.mode in ('playable','finish'):
                playable(assets)

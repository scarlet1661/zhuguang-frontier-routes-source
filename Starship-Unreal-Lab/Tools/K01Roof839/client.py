"""Photograph the two roof modules at the prior boarding and stern eyes and one matched high eye."""
import argparse
import os
import shutil
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
from K01Shoulder836.client import (
    BASE_ONLY, EVIDENCE, NORMAL, SEED, WIDE, background_scope, exterior, game,
    observe, prepare_playable, use_host_shell,
)

LAB = TOOLS.parent
BASE = EVIDENCE/'K01Service838'
BASE_MOUNT = BASE/'assets/9778ae434233/mounted'
OUT = EVIDENCE/'K01Roof839'
ROOF = 'roof-service.png'
PART = 'part_02484'


def observer():
    from Build516.benchmark import H
    prior = EVIDENCE/'K01Shoulder836/observer'
    folder = OUT/'observer'
    folder.mkdir(parents=True, exist_ok=True)
    hashes = game.read(prior/'build.json')['sourceHashes'].copy()
    sources = game.read(NORMAL/'acceptance-plan.json')['options']['baseline_sources']
    pins = {key:LAB/path for key,path in sources.items()}
    header = 'WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    pins[header] = EVIDENCE/'K01Cowl834/observer'/Path(header).name
    pins[observe.OWNER] = prior/Path(observe.OWNER).name
    src = LAB/'Plugins/WayfarerRuntime/Source'
    assert all(game.digest(pins.get(k,src/k))==h for k,h in hashes.items())
    code = pins[observe.OWNER].read_text('utf8')
    # Same high oblique direction as the established D2 roof eye, reframed
    # through the middle of the louvers and the two clips on the crew cover.
    for old, new in [
        ('FVector(-365,1450,365)', 'FVector(-946,1151,1001)'),
        ('FVector(-575,610,150)', 'FVector(43,222,362)'),
        ('Close ? 63.f','Close ? 47.f'),
        ('TEXT("shoulder-service.png")','TEXT("roof-service.png")'),
    ]:
        assert code.count(old)==1, old
        code = code.replace(old,new)
    path = folder/Path(observe.OWNER).name
    data = code.encode('utf8')
    if not path.exists() or path.read_bytes()!=data:
        path.write_bytes(data)
    pins[observe.OWNER], hashes[observe.OWNER] = path, game.digest(path)
    receipt = folder/'build.json'
    if not receipt.exists() or game.read(receipt)['sourceHashes']!=hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve('build'):
            observe.build(folder,809,isolated_sources=pins)
    result = game.read(receipt)
    binary = folder/result['binary']
    assert result['hostRestored'] and result['sourceHashes']==hashes and game.digest(binary)==result['sha256']
    return binary


def photograph(binary, assets, height):
    base = game.read(BASE/'playable.json')
    assert game.digest(BASE_MOUNT/'files.json')==base['bundleSha256']
    old = BASE/'shipping/after'/str(height)
    old_pin = game.read(old/'inputs.json')
    assert old_pin['mountedSHA256']==base['bundleSha256'] and old_pin['seedSHA256']==game.digest(SEED)
    mounted = assets/'mounted' if assets else BASE_MOUNT
    native = game.read(assets/'reopen.json') if assets else {}
    baseline = game.read(old/'captures.json')
    old_samples = {s['file']:s for s in baseline['samples']}
    folder = OUT/'shipping'/('after' if assets else 'before')/str(height)
    frames = (WIDE+([ROOF] if height==1080 else [])) if assets else [ROOF]
    pins = dict(seedSHA256=game.digest(SEED),mountedSHA256=game.digest(mounted/'files.json'),
                baselineDirectory=str(old),baselineImages={n:baseline['images'][n] for n in WIDE})
    assert all(game.digest(old/n)==h for n,h in pins['baselineImages'].items())
    if assets:
        assert native.keys()=={PART} and native==game.read(assets/'import.json')
        assert game.read(assets/'overlay.json')['baseMountedSHA256']==base['bundleSha256']
        pins['assetRecipe'] = assets.name
        if ROOF in frames:
            detail = OUT/'shipping/before'/str(height)
            cap = game.read(detail/'captures.json')
            assert game.read(detail/'inputs.json')['mountedSHA256']==base['bundleSha256']
            assert cap['clientSha256']==game.digest(binary) and game.digest(detail/ROOF)==cap['images'][ROOF]
            old_samples[ROOF] = cap['samples'][0]
            pins['baselineImages'][ROOF] = cap['images'][ROOF]
    def verify(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        assert [shot['file'] for shot in m['samples']]==frames
        for shot in m['samples']:
            name = shot['file']
            ref = old_samples.get(name,old_samples[WIDE[0]])
            if assets or name != ROOF:
                assert all(shot[k]==ref[k] for k in ('file','camera','rotation','fov'))
            else:
                assert shot['camera']=='X=-946.000 Y=1151.000 Z=1001.000' and shot['fov']==47
            assert shot['external'] and shot['exposure']==ref['exposure']
            assert (shot['vpWidth'],shot['vpHeight'])==(height*16//9,height)
            pieces, old_pieces = shot['meshParts'], ref['meshParts']
            assert pieces.keys()==old_pieces.keys() and PART in pieces
            for key, mesh in pieces.items():
                if key not in native:
                    assert mesh==old_pieces[key], key
                    continue
                expected=native[key]
                assert mesh['visible'] and not mesh['collision'] and mesh['mesh'].rsplit('.',1)[0]==expected['asset']
                assert mesh['triangles']==expected['triangles']
                assert {s:v.rsplit('.',1)[0] for s,v in mesh['materials'].items()}==expected['bindings']
                assert all(mesh[k]==old_pieces[key][k] for k in ('location','rotation','scale'))
    if not (folder/'captures.json').exists():
        exterior.observe_stop_request()
        os.environ[BASE_ONLY] = '0' if assets else '1'
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mounted,seed=SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=frames,distribution_check=verify)
        game.write(folder/'inputs.json',pins)
    assert game.read(folder/'inputs.json')==pins
    phase = game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    safety = game.read(folder/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    captures = game.read(folder/'captures.json')
    assert captures['clientSha256']==game.digest(binary) and all(game.digest(folder/n)==h for n,h in captures['images'].items())
    print(folder,flush=True)


def playable(binary, assets):
    prior = game.read(BASE/'playable.json')
    normal = Path(prior['executable'])
    assert game.digest(normal)==prior['binarySha256']
    prepare_playable(normal,output=OUT,build_name='K01-Roof-839-'+assets.name,
                     release_manifest=NORMAL/'static.json',overlay=assets/'mounted')
    p = OUT/'playable.json'
    row = game.read(p)
    working = Path(row['workingDirectory'])
    old = Path(prior['launcher'])
    launcher = working/old.name
    if not launcher.exists():
        shutil.copy2(old,launcher)
    assert game.digest(launcher)==prior['launcherSha256']
    assert Path(row['isolatedSave']).is_relative_to(working) and Path(row['isolatedSave']).stat().st_nlink==1
    assert all(game.digest(OUT/'shipping/after'/str(h)/'campaign-unreal.json')==row['initialSaveSha256'] for h in (720,1080))
    game.write(p,dict(row,launcher=str(launcher),launcherSha256=prior['launcherSha256'],
                      captureBinarySha256=game.digest(binary),installedOnDesktop=False))
    print(launcher,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--before',action='store_true')
    mode.add_argument('--after',type=Path)
    args=parser.parse_args()
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='K01 MAIN839 ordinary Shipping roof photographs'):
        binary=observer()
        if args.before:
            photograph(binary,None,1080)
        else:
            assets=args.after.resolve(strict=True)
            assert assets.parent==OUT/'assets'
            for height in (1080,720):
                photograph(binary,assets,height)
            playable(binary,assets)

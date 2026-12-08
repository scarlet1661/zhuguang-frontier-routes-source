"""Photograph zones 03/04 on the same Shipping path as MAIN835."""
import argparse
import os
from pathlib import Path
import shutil
import sys


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / 'Tools'))
from K01Cowl834.client import EVIDENCE, NORMAL, SEED, WIDE, background_scope, exterior, game, observe, prepare_playable, use_host_shell

BASE = EVIDENCE/'K01Cowl835'
MOUNT = BASE/'assets/5747c1689466/mounted'
OUT = EVIDENCE/'K01Shoulder836'
DETAIL = 'shoulder-service.png'
BASE_ONLY = 'WF_K01_SHOULDER836_CLOSE_ONLY'
PARTS = {'part_02487','part_02488'}


def observer():
    from Build516.benchmark import H
    folder = OUT/'observer'
    folder.mkdir(parents=True, exist_ok=True)
    baseline = EVIDENCE/'K01Cowl834/observer'
    hashes = game.read(baseline/'build.json')['sourceHashes'].copy()
    sources = game.read(NORMAL/'acceptance-plan.json')['options']['baseline_sources']
    pins = {key:LAB/path for key,path in sources.items()}
    for key in ('WayfarerRuntime/Private/WayfarerExteriorPresentation411.h', observe.OWNER):
        pins[key] = baseline/Path(key).name
    src = LAB/'Plugins/WayfarerRuntime/Source'
    assert all(game.digest(pins.get(k,src/k))==h for k,h in hashes.items())
    code = pins[observe.OWNER].read_text('utf8')
    for old,new in [
        ('const bool Close = !RevisedJoint || Step==2;',
         'const bool DetailOnly = FPlatformMisc::GetEnvironmentVariable(TEXT("WF_K01_SHOULDER836_CLOSE_ONLY")) == TEXT("1");\n'
         '        const bool Close = DetailOnly || Step==2;'),
        ('FVector(-1430,1260,37)', 'FVector(-365,1450,365)'),
        ('FVector(-1004,608,100)', 'FVector(-575,610,150)'),
        ('Close ? 55.f', 'Close ? 63.f'),
        ('TEXT("joint-grazing.png")','TEXT("shoulder-service.png")'),
        ('(ViewHeight>=1080 ? 3 : 2)', '(DetailOnly ? 1 : ViewHeight>=1080 ? 3 : 2)'),
    ]:
        assert code.count(old)==1, old
        code = code.replace(old,new)
    path = folder/Path(observe.OWNER).name
    data = code.encode('utf8')
    if not path.is_file() or path.read_bytes()!=data:
        path.write_bytes(data)
    pins[observe.OWNER],hashes[observe.OWNER] = path,game.digest(path)
    record = folder/'build.json'
    if not record.is_file() or game.read(record)['sourceHashes']!=hashes:
        exterior.observe_stop_request()
        game.guard.idle(H)
        with exterior.reserve('build'):
            observe.build(folder,809,isolated_sources=pins)
    checked = game.read(record)
    binary = folder/checked['binary']
    assert checked['hostRestored'] and checked['sourceHashes']==hashes and game.digest(binary)==checked['sha256']
    return binary


def photograph(binary, assets, height):
    mounted = assets/'mounted' if assets else MOUNT
    official = game.read(BASE/'playable.json')
    assert game.digest(MOUNT/'files.json')==official['bundleSha256']
    native = game.read(assets/'reopen.json') if assets else {}
    if assets:
        assert set(native)==PARTS and native==game.read(assets/'import.json')
    baseline = BASE/'shipping/after'/str(height)
    originals = game.read(baseline/'captures.json')
    assert originals['clientSha256']==official['binarySha256']
    assert game.read(baseline/'inputs.json')['seedSHA256']==game.digest(SEED)
    samples = {s['file']:s for s in originals['samples']}
    if assets and height==1080:
        close = OUT/'shipping/before/1080'
        close_meta = game.read(close/'captures.json')
        assert close_meta['clientSha256']==game.digest(binary)
        assert game.read(close/'inputs.json')['mountedSHA256']==official['bundleSha256']
        assert game.digest(close/DETAIL)==close_meta['images'][DETAIL]
        samples[DETAIL] = close_meta['samples'][0]
    frames = WIDE + ([DETAIL] if height==1080 else []) if assets else [DETAIL]
    folder = OUT/'shipping'/('after' if assets else 'before')/str(height)
    pins = dict(mountedSHA256=game.digest(mounted/'files.json'), baselineDirectory=str(baseline),
                baselineImages={n:originals['images'][n] for n in WIDE},seedSHA256=game.digest(SEED))
    for n in WIDE:
        assert game.digest(baseline/n)==pins['baselineImages'][n]
    if assets:
        pins['assetRecipe']=assets.name
        if height==1080:
            pins['baselineImages'][DETAIL]=close_meta['images'][DETAIL]

    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']]==frames
        for shot in metrics['samples']:
            name=shot['file']
            ref=samples[name] if name in samples else samples[WIDE[0]]
            if name==DETAIL and not assets:
                assert shot['camera']=='X=-365.000 Y=1450.000 Z=365.000'
                assert shot['fov']==63 and shot['external'] and shot['exposure']==ref['exposure']
            else:
                assert all(shot[k]==ref[k] for k in ('file','camera','rotation','fov','external','exposure'))
            assert (shot['vpWidth'],shot['vpHeight'])==(height*16//9,height)
            parts,old=shot['meshParts'],ref['meshParts']
            assert parts.keys()==old.keys() and PARTS<=parts.keys()
            for key,mesh in parts.items():
                if key not in native:
                    assert mesh==old[key], key
                    continue
                wanted=native[key]
                assert mesh['visible'] and not mesh['collision'] and mesh['mesh'].rsplit('.',1)[0]==wanted['asset']
                assert mesh['triangles']==wanted['triangles'], (key,mesh['triangles'],wanted['triangles'])
                assert {s:m.rsplit('.',1)[0] for s,m in mesh['materials'].items()}==wanted['bindings']
                assert all(mesh[k]==old[key][k] for k in ('location','rotation','scale'))

    if not (folder/'captures.json').exists():
        exterior.observe_stop_request()
        os.environ[BASE_ONLY]='0' if assets else '1'
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mounted,
                     seed=SEED,base_version=821,height=height,fixed_step=True,
                     expected_images=frames,distribution_check=verify)
        game.write(folder/'inputs.json',pins)
    assert game.read(folder/'inputs.json')==pins
    phase=game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    safe=game.read(folder/'client-safety.json')
    assert safe['exitCode']==safe['windows']==safe['endpoints']==0
    record=game.read(folder/'captures.json')
    assert record['clientSha256']==game.digest(binary) and all(game.digest(folder/n)==h for n,h in record['images'].items())
    print(folder,flush=True)


def playable(assets):
    previous=game.read(BASE/'playable.json')
    binary=Path(previous['executable'])
    assert game.digest(binary)==previous['binarySha256']
    prepare_playable(binary, output=OUT,build_name='K01-Shoulder-836-'+assets.name,
                     release_manifest=NORMAL/'static.json',overlay=assets/'mounted')
    path=OUT/'playable.json'
    row=game.read(path)
    old_launcher=Path(previous['launcher'])
    launcher=Path(row['workingDirectory'])/old_launcher.name
    if not launcher.exists():
        shutil.copy2(old_launcher,launcher)
    assert game.digest(launcher)==previous['launcherSha256']
    save=Path(row['isolatedSave'])
    assert save.is_relative_to(launcher.parent) and save.stat().st_nlink==1
    game.write(path,dict(row,launcher=str(launcher),launcherSha256=previous['launcherSha256'],
                         captureBinarySha256=game.read(OUT/'observer/build.json')['sha256'],installedOnDesktop=False))
    print(launcher,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('before','finish'))
    parser.add_argument('assets',nargs='?',type=Path)
    args=parser.parse_args()
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    OUT.mkdir(parents=True,exist_ok=True)
    with background_scope(OUT,task='K01 MAIN836 shoulder matched Shipping photographs'):
        binary=observer()
        if args.mode=='before':
            photograph(binary,None,1080)
        else:
            assets=args.assets.resolve(strict=True)
            assert assets.parent==OUT/'assets'
            for height in (1080,720):
                photograph(binary,assets,height)
            playable(assets)

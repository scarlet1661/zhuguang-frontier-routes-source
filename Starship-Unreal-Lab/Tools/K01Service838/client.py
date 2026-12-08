"""Match the final MAIN837 photos with an isolated MAIN838 Shipping client."""
import argparse
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0,str(LAB/'Tools'))
from K01Shoulder836.client import (
    BASE_ONLY, DETAIL, EVIDENCE, NORMAL, PARTS, SEED, WIDE, background_scope, exterior, game,
    prepare_playable, use_host_shell,
)

OUT = EVIDENCE/'K01Service838'
BASE = EVIDENCE/'K01Shoulder837'


def baseline(height):
    official = game.read(BASE/'playable.json')
    observer = EVIDENCE/'K01Shoulder836/observer'
    camera = game.read(observer/'build.json')
    binary = observer/camera['binary']
    assert game.digest(binary)==camera['sha256']==official['captureBinarySha256']
    folder = BASE/'shipping/after'/str(height)
    captures = game.read(folder/'captures.json')
    inputs = game.read(folder/'inputs.json')
    assert captures['clientSha256']==camera['sha256']
    assert inputs['mountedSHA256']==official['bundleSha256'] and inputs['seedSHA256']==game.digest(SEED)
    names = WIDE+([DETAIL] if height==1080 else [])
    assert list(captures['images'])==names
    assert all(game.digest(folder/name)==sha for name,sha in captures['images'].items())
    return binary,folder,captures


def photograph(assets,height,shipping):
    binary,prior,old = baseline(height)
    mounted = assets/'mounted'
    native = game.read(assets/'reopen.json')
    assert native == game.read(assets/'import.json') and set(native)==PARTS
    assert game.read(assets/'overlay.json')['baseMountedSHA256']==game.read(BASE/'playable.json')['bundleSha256']
    frames = list(old['images'])
    pins = dict(mountedSHA256=game.digest(mounted/'files.json'),assetRecipe=assets.name,
                baselineDirectory=str(prior),baselineImages=old['images'],seedSHA256=game.digest(SEED))
    folder = shipping/str(height)

    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']]==frames
        for shot,ref in zip(metrics['samples'],old['samples'],strict=True):
            assert all(shot[k]==ref[k] for k in ('file','camera','rotation','fov','external','exposure'))
            assert (shot['vpWidth'],shot['vpHeight'])==(height*16//9,height)
            parts,previous=shot['meshParts'],ref['meshParts']
            assert parts.keys()==previous.keys() and PARTS<=parts.keys()
            for key,mesh in parts.items():
                if key not in native:
                    assert mesh==previous[key],key
                    continue
                wanted=native[key]
                assert mesh['visible'] and not mesh['collision'] and mesh['mesh'].rsplit('.',1)[0]==wanted['asset']
                assert mesh['triangles']==wanted['triangles'], (key,mesh['triangles'],wanted['triangles'])
                assert {s:m.rsplit('.',1)[0] for s,m in mesh['materials'].items()}==wanted['bindings']
                assert all(mesh[k]==previous[key][k] for k in ('location','rotation','scale'))

    if not (folder/'captures.json').is_file():
        exterior.observe_stop_request()
        os.environ[BASE_ONLY]='0'
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mounted,seed=SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=frames,distribution_check=verify)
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


def playable(assets,shipping):
    previous=game.read(BASE/'playable.json')
    binary=Path(previous['executable'])
    assert game.digest(binary)==previous['binarySha256']
    prepare_playable(binary,output=OUT,build_name='K01-Service-838-'+assets.name,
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
    campaign_sha = row['initialSaveSha256']
    assert all(game.digest(shipping/str(h)/'campaign-unreal.json')==campaign_sha for h in (720,1080))
    game.write(path,dict(row,launcher=str(launcher),launcherSha256=previous['launcherSha256'],
                         captureBinarySha256=previous['captureBinarySha256'],installedOnDesktop=False))
    print(launcher,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assets',type=Path)
    parser.add_argument('--label',default='after')
    args=parser.parse_args()
    assert args.label==Path(args.label).name
    assets=args.assets.resolve(strict=True)
    assert assets.parent==OUT/'assets'
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='K01 MAIN838 ordinary matched Shipping photographs'):
        for height in (1080,720):
            photograph(assets,height,OUT/'shipping'/args.label)
        playable(assets,OUT/'shipping'/args.label)

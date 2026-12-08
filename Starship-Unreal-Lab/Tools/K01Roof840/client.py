"""Use the verified MAIN839 Shipping observer and its original 1080p cameras."""
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Roof839.client import (BASE_ONLY, EVIDENCE, NORMAL, PART, ROOF, SEED, WIDE,
                              background_scope, exterior, game, prepare_playable, use_host_shell)

BASE = EVIDENCE/'K01Roof839'
OUT = EVIDENCE/'K01Roof840'


def capture(assets, *, base=BASE, output=OUT, observer=BASE/'observer', build_name='K01-Roof-840-'):
    old_dir=base/'shipping/after/1080'
    new_dir=output/'shipping/after/1080'
    before = game.read(old_dir/'captures.json')
    build = game.read(observer/'build.json')
    binary = observer/build['binary']
    assert game.digest(binary) == before['clientSha256'] == build['sha256']

    prev = game.read(base/'playable.json')
    assert prev['captureBinarySha256'] == before['clientSha256']
    old_inputs = game.read(old_dir/'inputs.json')
    overlay = game.read(assets/'overlay.json')
    assert overlay['baseMountedSHA256'] == prev['bundleSha256'] == old_inputs['mountedSHA256']
    mount = assets/'mounted'
    assert game.digest(mount/'files.json') == overlay['mountedSHA256']
    assert all(game.digest(old_dir/name)==digest for name,digest in before['images'].items())
    assert old_inputs['seedSHA256'] == game.digest(SEED)
    native = game.read(assets/'reopen.json')
    assert native == game.read(assets/'import.json') and set(native)=={PART}

    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        samples = metrics['samples']
        assert [s['file'] for s in samples]==[*WIDE,ROOF]
        for seen, old in zip(samples,before['samples'],strict=True):
            assert all(seen[k]==old[k] for k in ('file','camera','rotation','fov','exposure','vpWidth','vpHeight','external'))
            assert (seen['vpWidth'],seen['vpHeight'])==(1920,1080)
            pieces = seen['meshParts']
            assert pieces.keys()==old['meshParts'].keys()
            assert all(pieces[k]==v for k,v in old['meshParts'].items() if k!=PART)
            piece = pieces[PART]
            assert piece['visible'] and not piece['collision']
            assert piece['triangles']==native[PART]['triangles']
            assert piece['mesh'].rsplit('.',1)[0]==native[PART]['asset']
            assert {k:v.rsplit('.',1)[0] for k,v in piece['materials'].items()}==native[PART]['bindings']
            assert all(piece[k]==old['meshParts'][PART][k] for k in ('location','rotation','scale'))

    pins = dict(seedSHA256=game.digest(SEED),mountedSHA256=overlay['mountedSHA256'],assetRecipe=assets.name,
                baselineDirectory=str(old_dir),baselineImages=before['images'])
    if not (new_dir/'captures.json').exists():
        exterior.observe_stop_request()
        os.environ[BASE_ONLY] = '0'
        game.capture('Distribution725',binary=binary,folder=new_dir,bundle_dir=mount,seed=SEED,
                     base_version=821,height=1080,fixed_step=True,expected_images=[*WIDE,ROOF],distribution_check=verify)
        game.write(new_dir/'inputs.json',pins)
    assert game.read(new_dir/'inputs.json')==pins
    phase = game.read(new_dir/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    safety = game.read(new_dir/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    captures = game.read(new_dir/'captures.json')
    assert captures['clientSha256']==before['clientSha256']
    assert all(game.digest(new_dir/name)==digest for name,digest in captures['images'].items())
    print(new_dir,flush=True)

    normal = Path(prev['executable'])
    assert game.digest(normal)==prev['binarySha256']
    prepare_playable(normal,output=output,build_name=build_name+assets.name,
                     release_manifest=NORMAL/'static.json',overlay=mount)
    path = output/'playable.json'
    row = game.read(path)
    working, old_launcher = Path(row['workingDirectory']), Path(prev['launcher'])
    launcher = working/old_launcher.name
    if not launcher.exists():
        shutil.copy2(old_launcher,launcher)
    assert game.digest(launcher)==prev['launcherSha256']
    assert Path(row['isolatedSave']).is_relative_to(working) and Path(row['isolatedSave']).stat().st_nlink==1
    assert game.digest(new_dir/'campaign-unreal.json')==row['initialSaveSha256']
    game.write(path,dict(row,launcher=str(launcher),launcherSha256=prev['launcherSha256'],
                         captureBinarySha256=build['sha256'],installedOnDesktop=False))
    print(launcher,flush=True)


if __name__=='__main__':
    assets = Path(sys.argv[1]).resolve(strict=True)
    assert assets.parent==OUT/'assets'
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='K01 MAIN840 ordinary Shipping roof review'):
        capture(assets)

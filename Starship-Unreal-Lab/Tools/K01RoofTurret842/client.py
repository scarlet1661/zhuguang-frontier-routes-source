"""Overlay only the four C meshes on 840r1 and reuse the measured 841 Shipping observer."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from K01Roof840.stage import background_scope, exterior, game, packet, use_host_shell
from K01Roof839.client import BASE_ONLY, EVIDENCE, NORMAL, ROOF, SEED, WIDE, prepare_playable

BASE = EVIDENCE/'K01Roof840r1'
MOUNT = BASE/'assets/1c30fd5fb2d2/mounted'
BASELINE = EVIDENCE/'K01RoofTurret841Scope'
OUT = EVIDENCE/'K01RoofTurret842'
SOURCE = EVIDENCE/'K01ShellMatch830/assets/539f2259009c/native'
LAYER = 'zzzzK01Turret842_9_P'
GROUP = '/Game/Turret250/Meshes/'
NAMES = tuple('SM_K01Def_'+p for p in ('base_T2','yaw','arm','carrier'))


def stage(arm_revision=False):
    rows = game.read(HERE/'model/manifest.json')['parts']
    assert set(rows) == set(NAMES)
    mount = MOUNT
    layer = LAYER
    if arm_revision:
        initial = OUT/'assets/a93420b61268'
        original = game.read(initial/'recipe.json')['rows']
        changed = {k for k, row in rows.items() if row['sha256'] != original[k]['sha256']}
        assert changed == {'SM_K01Def_arm'}, changed
        assert all(game.digest((HERE/'model'/row['fbx']).resolve()) == original[k]['sha256']
                   for k,row in rows.items() if k not in changed)
        rows = {k:rows[k] for k in changed}
        mount = initial/'mounted'
        assert game.digest(mount/'files.json') == game.read(initial/'overlay.json')['mounted']
        layer = 'zzzzzK01Turret842Arm_10_P'
    return stage_rows(rows, HERE/'model', mount, layer)


def stage_rows(rows, model, mount, layer):
    materials = {}
    for key, row in rows.items():
        assert row['asset'] == GROUP+key and set(row['slots']) == set(row['slotAssets'])
        src = (model/row['fbx']).resolve(strict=True)
        assert src.parent == model and game.digest(src) == row['sha256']
        row['fbx'] = str(src)
        for ref in row['slotAssets'].values():
            assert ref.startswith('/Game/K01ShellMatch830/Materials/'), ref
            materials[ref] = SOURCE/(ref.split('/Game/K01ShellMatch830/')[1]+'.uasset')
    deps = {}
    for ref, src in materials.items():
        parents = {v.decode() for v in re.findall(rb'/Game/[A-Za-z0-9_/-]+',src.read_bytes())} - {ref}
        deps.update(exterior.dependencies({p:p for p in parents}))
        assert all(exterior.relative(p) in deps for p in parents)
    previous = game.read(BASE/'playable.json')
    assert game.digest(MOUNT/'files.json') == previous['bundleSha256']
    recipe = dict(rows=rows,importer=game.digest(HERE/'native.py'),materials={k:game.digest(v) for k,v in materials.items()},
                  baseMounted=game.digest(mount/'files.json'))
    key = hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()[:12]
    dest = OUT/'assets'/key
    dest.mkdir(parents=True,exist_ok=True)
    game.write(dest/'recipe.json',recipe)
    groups = game.host/'Content/Turret250'
    donor_group = game.host/'Content/K01ShellMatch830'
    bundle = dest/'bundle'
    paths = [GROUP+name for name in NAMES if name in rows]
    if not (bundle/'files.json').exists():
        exterior.OUT = dest
        with exterior.reserve('cook'):
            exterior.observe_stop_request()
            game.guard.idle(game.host)
            assert not groups.exists() and not donor_group.exists()
            with exterior.stage(deps), ExitStack() as clean:
                donor_group.mkdir()
                clean.callback(donor_group.rmdir)
                donor_folder = donor_group/'Materials'
                donor_folder.mkdir()
                clean.callback(donor_folder.rmdir)
                for src in materials.values():
                    target = donor_folder/src.name
                    shutil.copy2(src,target)
                    clean.callback(target.unlink)
                try:
                    for phase in ('import','reopen'):
                        exterior.observe_stop_request()
                        env = dict(os.environ,WF_EXTERIOR_PHASE=phase,WF_EXTERIOR_LAB=str(LAB),
                                   WF_TURRET842_DIR=str(dest),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
                        args = [str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                                '-script='+str(HERE/'native.py'),*game.guard.FLAGS]
                        game.run_tool(args,game.host,phase,dest,env)
                        assert (dest/(phase+'.json')).is_file(), dest/(phase+'.log')
                    assert game.read(dest/'import.json') == game.read(dest/'reopen.json')
                    game.write(dest/'asset.json',dict(asset=paths[0],cookSinglePackageNoRefs=True))
                    game.bundle(dest,Path(paths[0][6:]),'K01RoofTurret842_'+key,extra_assets=paths[1:],
                                assets_only=True,container_name=layer)
                finally:
                    if groups.exists():
                        archive = dest/('native' if (bundle/'files.json').exists() else f'partial-{os.getpid()}')
                        assert not archive.exists()
                        groups.rename(archive)
    cooked = {line.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
              for line in (bundle/'io.txt').read_text('utf8').splitlines()}
    assert cooked == {p.removeprefix('/Game/') for p in paths}
    assert game.read(dest/'import.json') == game.read(dest/'reopen.json')
    mounted = packet(mount,bundle,dest/'mounted')
    game.write(dest/'overlay.json',dict(original=recipe['baseMounted'],layer=game.digest(bundle/'files.json'),
                                         mounted=game.digest(mounted/'files.json'),parts=paths))
    return dest


def capture(dest, *, output=OUT, reference=BASELINE/'shipping/after/1080'):
    observer = BASELINE/'observer'
    obs = game.read(observer/'build.json')
    binary = observer/obs['binary']
    previous = game.read(reference/'captures.json')
    assert game.digest(binary) == obs['sha256'] == previous['clientSha256']
    assert game.digest(SEED) == game.read(reference/'inputs.json')['seedSHA256']
    assert all(game.digest(reference/name)==sha for name,sha in previous['images'].items())
    folder = output/'shipping'/dest.name/'1080'
    expected = WIDE+[ROOF]
    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']] == expected
        for now, old in zip(metrics['samples'],previous['samples'],strict=True):
            assert all(now[k]==old[k] for k in ('file','camera','rotation','fov','exposure','meshParts','vpWidth','vpHeight','external'))
            assert now['dockedAt']=='haven' and now['freightPursuitCandidate']
            original = {t['asset']:t for t in old['turret']}
            for t in now['turret']:
                ref = original[t['asset']]
                assert t['visible'] and t['projected'] and all(t[k]==ref[k] for k in ('world','rotation','parent'))
                if '/Turret251/' in t['asset']:
                    assert t == ref
            assert len(now['turret'])==len(original)==5
    if not (folder/'captures.json').exists():
        os.environ[BASE_ONLY]='0'
        exterior.observe_stop_request()
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=dest/'mounted',seed=SEED,
                     base_version=821,height=1080,fixed_step=True,expected_images=expected,distribution_check=verify)
    phase = game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    safety = game.read(folder/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    shots = game.read(folder/'captures.json')
    assert shots['clientSha256']==obs['sha256'] and all(game.digest(folder/n)==h for n,h in shots['images'].items())
    assert shots['images'][ROOF]!=previous['images'][ROOF]
    game.write(folder/'inputs.json',dict(baselineDirectory=str(reference),baselineImages=previous['images'],
                                         mountedSHA256=game.digest(dest/'mounted/files.json'),seedSHA256=game.digest(SEED)))
    return folder


def playable(dest, *, output=OUT, prior_case=BASE, prefix='K01-Turret-C-842-', shipping_symbols=None):
    prior = game.read(prior_case/'playable.json')
    binary = Path(prior['executable'])
    assert game.digest(binary)==prior['binarySha256']
    prepare_playable(binary,output=output,build_name=prefix+dest.name,
                     release_manifest=NORMAL/'static.json',overlay=dest/'mounted',shipping_symbols=shipping_symbols)
    path = output/'playable.json'
    item = game.read(path)
    source = Path(prior['launcher'])
    launcher = Path(item['workingDirectory'])/source.name
    if not launcher.exists():
        shutil.copy2(source,launcher)
    assert game.digest(launcher)==prior['launcherSha256']
    assert Path(item['isolatedSave']).stat().st_nlink==1
    game.write(path,dict(item,launcher=str(launcher),launcherSha256=prior['launcherSha256'],installedOnDesktop=False))


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='K01 isolated C turret art and ordinary Shipping comparison'):
        assert sys.argv[1:] in ([],['--arm-r1'])
        assets = stage(arm_revision=bool(sys.argv[1:]))
        print(assets,flush=True)
        print(capture(assets),flush=True)
        playable(assets)

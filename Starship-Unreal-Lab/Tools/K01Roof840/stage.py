"""Stage the roof's eleven existing materials and cook one cumulative MAIN840 mesh."""
import hashlib
import json
import os
from contextlib import ExitStack
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0,str(LAB/'Tools'))
from K01Service838.stage import background_scope, exterior, game, packet, use_host_shell

EVIDENCE = LAB/'Automation/Evidence'
PREV = EVIDENCE/'K01Roof839'
MOUNT = PREV/'assets/494836344f4f/mounted'
SOURCE = MOUNT.parent
OUT = EVIDENCE/'K01Roof840'
NAME = 'part_02484'
ASSET = '/Game/K01Cowl834/Meshes/'+NAME
CONTAINER = 'zzzzK01Roof840_7_P'


def inputs(here=HERE, prev=PREV, source=SOURCE, container=CONTAINER):
    mount=source/'mounted'
    old = game.read(source/'recipe.json')['rows'][NAME]
    rows = game.read(here/'model/manifest.json')['parts']
    assert set(rows)=={NAME}
    row = rows[NAME]
    assert row['asset']==old['asset']==ASSET and row['slots']==old['slots']
    assert row['slotAssets']==old['slotAssets'] and row['uvChannels']==old['uvChannels']==2
    assert len(row['orientationWitnessesLocalCm'])==3
    assert max(abs(a-b) for a,b in zip(row['pivotCm'],old['sourcePivotCm'],strict=True)) < .01
    row['sourcePivotCm'] = old['sourcePivotCm']
    src=(here/'model'/row['fbx']).resolve(strict=True)
    assert src.parent==here/'model' and row['sha256']==game.digest(src) and row['sha256']!=old['sha256']
    row['fbx']=str(src)
    ref=game.read(prev/'shipping/after/1080/captures.json')['samples'][0]['meshParts'][NAME]
    assert ref['mesh'].rsplit('.',1)[0]==ASSET and ref['triangles']==old['triangles']
    assert ref['visible'] and not ref['collision'] and game.digest(mount/'files.json')==game.read(prev/'playable.json')['bundleSha256']

    library=game.read(EVIDENCE/'K01Cowl834/assets/1b938bf40934/recipe.json')
    deps={Path(rel):LAB/rel for rel in library['dependencies']}
    assert all(game.digest(src)==library['dependencies'][rel.as_posix()] for rel, src in deps.items())
    sources={'K01ShellMatch830':EVIDENCE/'K01ShellMatch830/assets/539f2259009c/native',
             'K01Cowl833':EVIDENCE/'K01Cowl833/assets/3b53afa9fb52/native'}
    bound=set(row['slotAssets'].values())
    atlases={asset:values for asset,values in library['atlases'].items() if asset in bound}
    use=bound|{a['baseColor'] for a in atlases.values()}
    donors={}
    for asset,digest in library['donors'].items():
        if asset in use:
            owner,local=asset.removeprefix('/Game/').split('/',1)
            donor=(sources[owner]/local).with_suffix('.uasset')
            assert game.digest(donor)==digest,donor
            donors[asset]=donor
    assert all(asset in donors or exterior.relative(asset) in deps for asset in bound)
    info=dict(rows=rows,atlases=atlases,importer=game.digest(here/'native.py'),
              baseMounted=game.digest(mount/'files.json'),container=container,
              materialRecipe=game.digest(EVIDENCE/'K01Cowl834/assets/1b938bf40934/recipe.json'))
    return info,donors,deps


def deliver(dest, mount=MOUNT, container=CONTAINER):
    native=game.read(dest/'import.json')
    assert native==game.read(dest/'reopen.json') and set(native)=={NAME}
    bundle=dest/'bundle'
    keys={line.split(' "../../../HostProject/Content/')[1].rstrip('"').rsplit('.',1)[0]
          for line in (bundle/'io.txt').read_text('utf8').splitlines()}
    assert keys=={ASSET.removeprefix('/Game/')}
    files=game.read(bundle/'files.json')
    assert set(files)=={container+s for s in ('.pak','.ucas','.utoc')}
    mounted=packet(mount,bundle,dest/'mounted')
    item=native[NAME]
    row=game.read(dest/'recipe.json')['rows'][NAME]
    game.write(dest/'overlay.json',dict(
        baseMounted=str(mount),baseMountedSHA256=game.digest(mount/'files.json'),container=container,
        bundleSHA256=game.digest(bundle/'files.json'),mountedSHA256=game.digest(mounted/'files.json'),
        reopenSHA256=game.digest(dest/'reopen.json'),parts={NAME:dict(asset=ASSET,triangles=item['triangles'],
                                               fbxSHA256=row['sha256'],bindings=item['bindings'])}))


def stage(here=HERE, prev=PREV, source=SOURCE, container=CONTAINER, output=OUT):
    info,donors,deps=inputs(here,prev,source,container)
    key=hashlib.sha256(json.dumps(info,sort_keys=True).encode()).hexdigest()[:12]
    dest=output/'assets'/key
    src=Path(info['rows'][NAME]['fbx'])
    pin=dest/'input'/src.name
    pin.parent.mkdir(parents=True,exist_ok=True)
    if not pin.exists():
        shutil.copy2(src,pin)
    assert game.digest(pin)==info['rows'][NAME]['sha256']
    info['rows'][NAME]['fbx']=str(pin)
    game.write(dest/'recipe.json',info)
    if (dest/'bundle/files.json').is_file():
        deliver(dest,source/'mounted',container)
        return dest
    exterior.OUT=dest
    group=game.host/'Content/K01Cowl834'
    with exterior.reserve('cook'):
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        assert not group.exists(),group
        with exterior.stage(deps), ExitStack() as clean:
            folders=sorted({(game.host/exterior.relative(a)).parent for a in donors})
            for path in sorted({d.parent for d in folders})+folders:
                assert not path.exists(),path
                path.mkdir()
                clean.callback(path.rmdir)
            for asset,file in donors.items():
                target=game.host/exterior.relative(asset)
                shutil.copy2(file,target)
                clean.callback(target.unlink)
            try:
                for phase in ('import','reopen'):
                    exterior.observe_stop_request()
                    cmd=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                         '-script='+str(here/'native.py'),*game.guard.FLAGS]
                    env=dict(os.environ,WF_K01_ROOF840=str(dest),WF_EXTERIOR_LAB=str(LAB),WF_EXTERIOR_PHASE=phase,
                             WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
                    game.run_tool(cmd,game.host,phase,dest,env)
                    assert (dest/(phase+'.json')).is_file(), dest/(phase+'.log')
                assert game.read(dest/'import.json')==game.read(dest/'reopen.json')
                game.write(dest/'asset.json',dict(asset=ASSET,cookSinglePackageNoRefs=True))
                game.bundle(dest,Path(ASSET[6:]),output.name+'_'+key,assets_only=True,container_name=container)
            finally:
                if group.exists():
                    archive=dest/('native' if (dest/'bundle/files.json').is_file() else f'partial-{os.getpid()}')
                    assert not archive.exists(),archive
                    group.rename(archive)
    deliver(dest,source/'mounted',container)
    return dest


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT/'assets',task='K01 MAIN840 normal-token isolated roof import, reopen and cook'):
        print(stage(),flush=True)

"""Review a committed private mine module without replacing the shared collision mesh."""
import os
from pathlib import Path
import subprocess
import sys
import shutil

import numpy as np
from candidate_review import game, observe_stop_request
from extraction_face import released
from launch_channel import unpack,k
from Workflow.resource_budget import reserve

out = game.lab / 'Automation/Evidence/CrewModule617'
contract = game.lab / 'Docs/ArtContracts/ART-WORLD-11-crew-module-main616.json'
asset = '/Game/World428/CrewModule617/Meshes/SM_W11_Mine_CrewModule'
key = 'belt_mine/reuse00'


def admit(handoff):
    root = game.lab.parent
    c = game.read(contract)
    h = game.read(handoff)
    assert game.digest(contract).startswith(h['contract']['sha256Prefix'])
    delivery = h['deliver']
    package = (root / delivery['package']).resolve()
    assert package.parent == handoff.parent
    manifest = package / 'SHA256SUMS.txt'
    # The author's delivery folder can appear during a rebuild. Require the
    # complete indexed file list plus the committed handoff and manifest.
    for p in (handoff, manifest):
        rel = p.relative_to(root).as_posix()
        subprocess.run(['git','cat-file','-e','HEAD:'+rel],cwd=root,check=True)
        subprocess.run(['git','diff','--quiet','HEAD','--',rel],cwd=root,check=True)
    assert game.digest(manifest) == delivery['sha256sums']
    files = {}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha, name = line.split(maxsplit=1)
        p = (package / name.lstrip('*')).resolve()
        assert p.is_relative_to(package) and p not in files and game.digest(p) == sha
        files[p] = sha
    assert set(files) | {manifest} == {p for p in package.rglob('*') if p.is_file()}
    for source in c['sources'].values():
        assert game.digest(root/source['path']) == source['sha256']
    fbx = package / delivery['fbx']['path']
    assert files[fbx] == delivery['fbx']['sha256']
    candidate = unpack(fbx)
    old = unpack(root/c['sources']['fbx2']['path'])
    assert candidate['names'] == old['names'] == c['materials']
    assert np.array_equal(candidate['vertices'].min(0),old['vertices'].min(0))
    assert np.array_equal(candidate['vertices'].max(0),old['vertices'].max(0))
    rows = game.read(root/c['sources']['assembly']['path'])['pieces']
    original = next(r for r in rows if r['id']==key)
    assert 'visualAsset' not in original
    out.mkdir(parents=True,exist_ok=True)
    game.write(out/'admission.json',dict(fbx=str(fbx),fbxSHA=files[fbx],manifestSHA=game.digest(manifest),
        slots=candidate['names'],counts=np.bincount(candidate['slots']).tolist(),original=original['asset'],asset=asset))


def prepare(folder=out):
    game.guard.idle(game.host)
    # The small editor host doesn't carry the station material library. Use
    # the original packages from the retained desktop packaging project.
    art=Path(os.environ['TEMP'])/'WayfarerPackaging/20261031-182805-0c5b8b53/Content/World269Ready'
    shared=game.read(folder/'admission.json')['slots']
    dependencies=[*(Path('Materials')/(n+'.uasset') for n in [*shared,'M_W02_Hull','M_W02_Opaque']),
                  *(Path('Textures')/('T_W02_HullPanel_'+n+'.uasset') for n in ('BaseColor','Normal','ORM'))]
    for rel in dependencies:
        original=art/rel
        dest=game.host/'Content/World269Ready'/rel
        if not dest.exists():
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(original,dest)
        assert game.digest(original)==game.digest(dest)
    import_and_reopen(folder)
    table = game.read(released/'assembly-candidate.json')
    row = next(r for r in table['pieces'] if r['id']==key)
    assert row['asset']==game.read(folder/'admission.json')['original'] and 'visualAsset' not in row
    row['visualAsset'] = asset
    if not (folder/'bundle/files.json').exists():
        game.bundle(folder,Path(asset[6:]),'CrewModule617Cook-'+folder.name,assembly=table)


def import_and_reopen(folder):
    script = Path(__file__).with_name('crew_module_asset.py')
    for phase in ('import','reopen'):
        report = folder/(phase+'.json')
        if report.exists():
            assert game.read(report)['fbxSHA'] == game.read(folder/'admission.json')['fbxSHA']
            continue
        label = phase
        index = 1
        while (folder/(label+'.log')).exists():
            index += 1
            label = f'{phase}-r{index}'
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(script),*game.guard.FLAGS],game.host,label,folder,
                dict(os.environ,WF_CREW617_OUT=str(folder),WF_CAVERN613_LAB=str(game.lab),WF_CREW617_PHASE=phase,WAYFARER_COMMANDLET='1'))
    assert game.read(folder/'import.json') == game.read(folder/'reopen.json')
    game.write(folder/'asset.json',game.read(folder/'reopen.json'))


def reference():
    folder=out/'reference-lod0'
    folder.mkdir(exist_ok=True)
    spec=game.read(contract)['sources']['fbx0']
    src=game.lab.parent/spec['path']
    assert game.digest(src)==spec['sha256']
    model=unpack(src)
    assert len(model['slots'])==1372
    receipt=dict(fbx=str(src),fbxSHA=spec['sha256'],slots=model['names'],counts=np.bincount(model['slots']).tolist(),
                 original='/Game/World428/Reuse/SM_W02_Relay_ServiceModule',asset=asset)
    game.write(folder/'admission.json',receipt)
    private=game.host/'Content'/(asset[6:]+'.uasset')
    if not (folder/'bundle/files.json').exists():
        prepare(folder)
    if private.exists():
        assert game.read(folder/'import.json')['fbxSHA']==spec['sha256']
        assert game.digest(private)==game.read(folder/'import-asset.json')['sha256']
        assert private.resolve().is_relative_to((game.host/'Content/World428/CrewModule617').resolve())
        assert folder.resolve().is_relative_to((game.lab/'Automation/Evidence/CrewModule617').resolve())
        assert not (folder/private.name).exists()
        shutil.move(private,folder/private.name)


def cheeks():
    folder=out/'cheeks'
    fbx_dir=folder/'fbx'
    fbx_dir.mkdir(exist_ok=True,parents=True)
    admission=game.read(out/'admission.json')
    src=Path(admission['fbx'])
    assert game.digest(src)==admission['fbxSHA']=='fa52029a37f98fea8dd97224507ed8388c94152a7dba5c375e41208cb33b722f'
    model=unpack(src)
    groups=[]
    for line in (src.parent.parent/'obj'/(src.stem+'.obj')).read_text('utf8').splitlines():
        if line.startswith('g '):group=line[2:]
        if line.startswith('f '):groups.append(group)
    # Station X is raw FBX Y. Only the four outward side-plate faces
    # have a constant raw Y in the saddle group.
    mask=(np.array(groups)=='tank_port_saddle') & (np.ptp(model['tris'][:,:,1],axis=1)<.001)
    assert mask.sum()==4 and np.all(model['slots'][mask]==model['names'].index('MI_AGP006_StructureDark'))
    doc=k.read(src)
    geometry=next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
    layer=geometry.one('LayerElementMaterial').one('Materials')
    values=k.value(layer.props[0]).copy()
    values[mask]=model['names'].index('MI_AGP006_HullPanel')
    layer.props[0]=k.array(chr(layer.props[0][0]),values)
    revised=fbx_dir/src.name
    revised.write_bytes(k.write_bytes(doc))
    checked=unpack(revised)
    assert np.array_equal(checked['slots'],values) and np.array_equal(np.where(checked['slots']!=model['slots'])[0],np.flatnonzero(mask))
    for attr in ('vertices','indices','tris','normals','uv'):assert np.array_equal(checked[attr],model[attr])
    game.write(folder/'admission.json',dict(admission,fbx=str(revised),fbxSHA=game.digest(revised),
        counts=np.bincount(values).tolist(),changedMaterialFaces=np.flatnonzero(mask).tolist(),authorFBX=game.digest(src)))
    private=(game.host/'Content'/(asset[6:]+'.uasset')).resolve()
    backup=(out/'author-import.uasset').resolve()
    assert private.is_relative_to((game.host/'Content/World428/CrewModule617').resolve()) and backup.parent==out.resolve()
    identity=game.read(out/'import-asset.json')['sha256']
    if not backup.exists():
        assert game.digest(private)==identity
        shutil.move(private,backup)
    assert game.digest(backup)==identity
    prepare(folder)


if __name__=='__main__':
    observe_stop_request()
    action = sys.argv[1]
    if action=='admit':
        admit(Path(sys.argv[2]).resolve())
    elif action=='prepare':
        prepare()
    elif action=='reference':
        reference()
    elif action=='cheeks':
        cheeks()
    elif action.startswith('cheeks-') and action[7:] in ('720','1080'):
        binary=out/'build'/game.exe.name
        assert game.digest(binary)==game.read(out/'build/build.json')['sha']
        folder=out/'cheeks'
        game.capture('Cavern615',binary=binary,folder=folder/action[7:],bundle_dir=folder/'bundle',
                     height=int(action[7:]),base_version=615)
    elif action in ('reference-photo','reference-query'):
        binary=out/'build'/game.exe.name
        assert game.digest(binary)==game.read(out/'build/build.json')['sha']
        game.capture('OuterRoute' if action=='reference-query' else 'Cavern615',binary=binary,
                     folder=out/action,bundle_dir=out/'reference-lod0/bundle',base_version=615)
    elif action in ('720','1080','query'):
        proof = game.read(out/'build/build.json')
        binary = out/'build'/game.exe.name
        assert proof['hostRestored'] and game.digest(binary)==proof['sha']
        game.capture('OuterRoute' if action=='query' else 'Cavern615',binary=binary,folder=out/action,
                     bundle_dir=out/'bundle',height=720 if action=='query' else int(action),base_version=615)
    else:
        raise ValueError(action)

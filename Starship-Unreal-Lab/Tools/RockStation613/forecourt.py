"""Admit and photograph the single MAIN614 forecourt revision with the selected photo material."""
import os
import sys
from pathlib import Path
import numpy as np
from candidate_review import editor, family, game, observe_stop_request
from candidate_space import unpack
from launch_channel import folder
from light_probe import integrated

out=game.lab/'Automation/Evidence/RockStation614/forecourt'
package=family/'candidate-forecourt-ledges-p0'

def prepare():
    out.mkdir(parents=True,exist_ok=True)
    handoff=game.read(family/'handoff-main614-forecourt-ledges.json')['deliver']
    manifest=package/'SHA256SUMS.txt'
    assert game.digest(manifest)==handoff['sha256sums']=='94d60ea9ea985b12df1d072405a407597efeb52e8b64ae998a3a88d8ec224e35'
    entries={}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha,name=line.split(maxsplit=1)
        path=(package/name).resolve()
        assert path.is_relative_to(package.resolve()) and path not in entries and game.digest(path)==sha
        entries[path]=sha
    assert set(entries)|{manifest}=={p for p in package.rglob('*') if p.is_file()}
    fbx=package/handoff['fbx']['path']
    assert entries[fbx]==handoff['fbx']['sha256']
    base=folder/fbx.name
    scope=game.read(folder/'face-coverage/forecourt-scope.json')
    assert game.digest(base)==scope['source']
    delta=game.read(package/'data/changed-faces.json')
    assert set(delta['scopedSourceTriangles'])==set(scope['zeroBasedFBXTriangleOrdinals'])
    assert set(delta['replacedSourceTriangles'])<=set(delta['scopedSourceTriangles'])
    a,b=unpack(base),unpack(fbx)
    old=np.ones(len(a['tris']),bool);old[delta['replacedSourceTriangles']]=False
    new=np.ones(len(b['tris']),bool);new[[f['ordinal'] for f in delta['newTriangles']]]=False
    for key in ['tris','normals','uv','slots']:
        assert np.array_equal(a[key][old],b[key][new]),key
    assert a['names']==b['names']
    edge=np.unique(scope['lockedBoundaryVertexEdges'])
    assert np.array_equal(a['vertices'][edge],b['vertices'][edge])
    game.write(out/'admission.json',dict(fbx=str(fbx),fbxSHA=entries[fbx],manifest=game.digest(manifest),files=len(entries)+1,
        base=game.digest(base),unchangedTriangles=int(old.sum()),lockedEdges=len(scope['lockedBoundaryVertexEdges']),
        slotTriangles=np.bincount(b['slots']).tolist()))
    for phase in ('forecourt-create','forecourt-reopen'):
        if not (out/(phase+'.json')).exists():editor('candidate_asset.py',phase)
    info=game.read(out/'forecourt-reopen.json')
    assert game.read(out/'forecourt-create.json')|{'phase':'forecourt-reopen'}==info
    table=game.read(folder/'bundle/assembly.json')
    rock=next(r for r in table['pieces'] if r['id']=='belt_mine/foundation574/rock00')
    rock['asset']=info['asset']
    assert info['siteBoundsCm']==game.read(folder/'launch-reopen.json')['siteBoundsCm']
    cuts=game.read(folder.parent/'rock-joint/check-join.json')
    game.write(out/'asset.json',info)
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(info['asset'][6:]),'RockStation614ForecourtCook',assembly=table,
                    extra_assets=[*[r['asset'] for r in cuts.values()],'/Game/World428/RockStation614/M_CavernFabricPhoto',
                                  '/Game/World428/RockStation614/T_CavernFabricPhoto'])

def capture(height):
    binary=integrated/'build'/game.exe.name
    assert game.digest(binary)==game.read(integrated/'build/build.json')['sha']
    game.capture('Cavern613',binary=binary,folder=out/'mounted'/str(height),bundle_dir=out/'mounted/bundle',height=height)

def mount():
    # Exact package name is part of the shipped cave/collision contract.
    # Duplicate with Unreal so the internal package name and its references are correct.
    mounted=out/'mounted'
    mounted.mkdir(exist_ok=True)
    old=game.read(folder/'launch-reopen.json')
    live=game.host/'Content'/(old['asset'][6:]+'.uasset')
    backup=mounted/'before-mount.uasset'
    marker=mounted/'original.json'
    if not marker.exists():
        assert live.is_file() and not backup.exists()
        game.write(marker,dict(path=str(live),sha=game.digest(live)))
    original=game.read(marker)['sha']
    game.guard.idle(game.host)
    if not backup.exists():
        assert game.digest(live)==original
        os.replace(live,backup)
    assert game.digest(backup)==original
    try:
        if not live.exists():editor('candidate_asset.py','forecourt-mount')
        info=game.read(out/'forecourt-mount.json')
        assert info['asset']==old['asset'] and info['fbxSHA']==game.read(out/'admission.json')['fbxSHA']
        assert live.exists() and game.digest(live)!=original
        game.write(mounted/'asset.json',info)
        table=game.read(folder/'bundle/assembly.json')
        cuts=game.read(folder.parent/'rock-joint/check-join.json')
        if not (mounted/'bundle/files.json').exists():
            game.bundle(mounted,Path(info['asset'][6:]),'RockStation614MountedCook',assembly=table,
                        extra_assets=[*[r['asset'] for r in cuts.values()],'/Game/World428/RockStation614/M_CavernFabricPhoto',
                                      '/Game/World428/RockStation614/T_CavernFabricPhoto'])
        assert (mounted/'bundle/assembly.json').read_bytes()==(folder/'bundle/assembly.json').read_bytes()
        import shutil
        shutil.copy2(live,mounted/'SM_W14_MotherRock.uasset')
    finally:
        os.replace(backup,live)
    assert game.digest(live)==original
    game.write(mounted/'restore.json',dict(hostRestored=True,sha=original))

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='mount':mount()
    else:capture(int(sys.argv[1]))

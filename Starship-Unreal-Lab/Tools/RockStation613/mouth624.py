"""Prepare and photograph the two delivered mine surfaces together on the ordinary voyage."""
import sys
from pathlib import Path

from candidate_review import family, game, observe_stop_request
from crew_module_review import import_and_reopen
from mouth_surface_check import read_obj, check, unpack
from RockStation613 import desktop_capture
from Workflow import plan

lab=game.lab
out=lab/'Automation/Evidence/Mouth624'
rim=out.parent/'Rim621'
previous=out.parent/'Gantry618'
normal=out/'normal'
wall_asset='/Game/World428/NorthWall624/SM_NorthMouthGallery'
table=out/'assembly-candidate.json'
live=lab/'Content/World428/Data/assembly.json'


def prepare():
    h=game.read(family/'handoff-main622-north-mouth-surface.json')
    package=lab.parent/h['deliver']['package']
    manifest=package/'SHA256SUMS.txt'
    assert game.digest(manifest)==h['deliver']['sha256sums']=='34854e929afabdfb06faeaffe9bf412ea831f13851d9eadd5e55af457c40d1f5'
    files={}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha,name=line.split(maxsplit=1)
        path=(package/name.lstrip('*')).resolve()
        assert path.is_relative_to(package) and path not in files and game.digest(path)==sha
        files[path]=sha
    assert set(files)|{manifest}=={p for p in package.rglob('*') if p.is_file()}
    assert len(files)+1==h['deliver']['files']
    contract=lab.parent/h['contract']['path']
    assert game.digest(contract).startswith(h['contract']['sha256Prefix'])
    c=game.read(contract);obj=lab.parent/c['inputGeometry']['path']
    assert game.digest(obj)==c['inputGeometry']['sha256']
    fbx=package/h['deliver']['fbx']['path']
    assert files[fbx]==h['deliver']['fbx']['sha256']
    model=unpack(fbx);vertices,indices=read_obj(obj)
    info=check(vertices,indices,model,c['required']['materials'])
    assert info['perSlot']==[872,172]
    mapping=game.read(package/'data/slot-face-table.json')['faces']
    assert all(r['face']==i and r['slot']==s and r['objCorners']==idx.tolist()
               for i,(r,s,idx) in enumerate(zip(mapping,model['slots'],indices,strict=True)))
    out.mkdir(exist_ok=True)
    gray=game.read(out.parent/'Transfer622/clear/asset.json')
    game.write(out/'admission.json',dict(asset=wall_asset,original=game.read(rim/'admission.json')['original'],
        slots=model['names'],counts=info['perSlot'],fbx=str(fbx),fbxSHA=files[fbx],siteBoundsCm=gray['boundsCm'],
        geometryAndUV=info,manifestSHA=game.digest(manifest),files=len(files)+1))
    game.guard.idle(game.host)
    import_and_reopen(out)
    assert game.digest(live)==game.read(previous/'desktop-installation.json')['installedAssemblySHA']
    assembly=game.read(live)
    rock,=[r for r in assembly['pieces'] if r['id']=='belt_mine/foundation574/rock00']
    assert 'visualAsset' not in rock and rock['asset']==game.read(rim/'admission.json')['original']
    rock['visualAsset']=game.read(rim/'reopen.json')['asset']
    new=dict(rock,id='belt_mine/north-wall624',asset=wall_asset,boundsUeCm=gray['boundsCm'])
    del new['visualAsset']
    assembly['pieces'].append(new)
    assembly['instances']=len(assembly['pieces'])
    game.write(table,assembly)


def scope():
    normal.mkdir(exist_ok=True)
    paths=[plan.SOURCE/'WayfarerRuntime/Private'/f for f in ('WayfarerOuterArt.cpp','WayfarerCavern613Audit.inl')]
    paths += [table,Path(__file__),Path(__file__).with_name('crew_module_asset.py'),
              Path(__file__).with_name('mouth_surface_check.py'),'Tools/UI298/release.py','Tools/Workflow/plan.py','Tools/Session370/capture.py']
    for folder in (out,rim):
        native=game.read(folder/'reopen.json')
        p=game.host/'Content'/(native['asset'][6:]+'.uasset')
        assert game.digest(p)==game.read(folder/'import-asset.json')['sha256']
        paths.append(p)
    p=plan.create(paths,task='MAIN624',publish=True,impacts=['visual'],baseline=previous/'normal/static.json',
        scope_review='Two visual meshes and unchanged natural/cut materials at the belt mine. Original query, ship route, lights and transactions retained. At berth verify visibility, collision owners and materials.')
    game.write(normal/'acceptance-plan.json',p)
    game.write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in desktop_capture.states])


def capture(height):
    desktop_capture.out,desktop_capture.normal=out,normal
    desktop_capture.capture(height)
    route=game.read(out/f'terminal/shipping/{height}/phase-108.json')['presentationMetrics']
    assert route['rimAtBerth'] and route['wallAtBerth']


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    else:{'prepare':prepare,'plan':scope}[action]()

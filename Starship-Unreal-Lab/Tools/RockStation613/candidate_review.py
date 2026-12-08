"""Admission and isolated review of the artist's cavern, identified by its frozen checksum list."""
import os
import sys
from pathlib import Path
import playable_study as game
from Workflow.resource_budget import reserve

out = game.study/'author-p0'
family = game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1'
package = family/'candidate-cavern-station-p0'
target_manifest = '375c366fd0312d5e42fddc447a4cd15ec0a40ed26e5242c14c05c30ffa43428f'

def admission():
    manifest = package/'SHA256SUMS.txt'
    handoff = game.read(family/'handoff-main613-cavern-station.json')
    assert target_manifest==game.digest(manifest)==handoff['deliver']['sha256sums']
    files = {}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha,name = line.split(maxsplit=1)
        file = (package/name).resolve()
        assert file.is_relative_to(package.resolve()) and file not in files and game.digest(file)==sha
        files[file]=sha
    assert set(files)|{manifest}=={p for p in package.rglob('*') if p.is_file()}
    assert len(files)+1==handoff['deliver']['files']
    fbx = package/handoff['deliver']['fbx']['path']
    assert files[fbx]==handoff['deliver']['fbx']['sha256']
    contract=game.lab/'Docs/ArtContracts/ART-WORLD-14-rock-station-main613.json'
    assert game.digest(contract).startswith(handoff['contract']['sha256Prefix'])
    out.mkdir(exist_ok=True)
    game.write(out/'admission.json',dict(manifest=target_manifest,files=len(files)+1,fbx=str(fbx),fbxSHA=files[fbx],
          contractSHA=game.digest(contract),siteBoundsCm=[[v*100 for v in end] for end in handoff['geometry']['boundsM']]))

def editor(script,phase):
    game.guard.idle(game.host)
    args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
          '-script='+str(Path(__file__).with_name(script)),*game.guard.FLAGS]
    env=dict(os.environ,WF_CAVERN613_LAB=str(game.lab),WF_CAVERN_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    label=phase
    attempt=1
    while (out/(label+'.log')).exists():
        attempt+=1
        label=f'{phase}-r{attempt}'
    with reserve('texture'):
        game.run_tool(args,game.host,label,out,env)

def prepare():
    admission()
    host_file=game.host/'Content/World428/RockStation613/SM_W14_MotherRock.uasset'
    for phase in (('reopen',) if host_file.exists() else ('create','reopen')):
        if not (out/(phase+'.json')).exists():editor('candidate_asset.py',phase)
    if (out/'create.json').exists():
        assert game.read(out/'create.json')|{'phase':'reopen'}==game.read(out/'reopen.json')

def build(folder=None):
    sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
    import flight_audit
    flight_audit.OUT=(folder or out)/'build'
    flight_audit.OUT.mkdir(exist_ok=True,parents=True)
    assert not (flight_audit.OUT/'build.json').exists()
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),flight_audit.OUT/'authorization.json',0)
    source=game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    flight_audit.build(prepare=lambda:None,audit=source/'WayfarerPatch323Audit.inl',edit_names=set(),marker='mine cavern return voyage')

def cut():
    import numpy as np
    from north_drift import cutting_solid
    verts,ids=np.unique(np.round(cutting_solid()[0]*100,4).reshape(-1,3),axis=0,return_inverse=True)
    faces=ids.reshape(-1,3)
    # A convex, clockwise cutting operand in station space.
    for f in faces:
        a,b,c=verts[f]
        if np.dot(np.cross(b-a,c-a),a-verts.mean(axis=0))>0:f[:]=f[::-1]
    table=game.read(game.lab/'Content/World428/Data/assembly.json')
    spec=[]
    for number,visual in [('006','Finish568'),('007','RockMain583')]:
        row=next(r for r in table['pieces'] if r['id']=='belt_mine/'+number)
        query=row['asset']
        native=Path(query.removeprefix('/Game/')+'.uasset')
        source=game.lab/'Content'/native
        dest=game.host/'Content'/native
        if not dest.exists():
            import shutil
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,dest)
        assert game.digest(source)==game.digest(dest)
        skin='/Game/World428/'+visual+'/Meshes/'+native.stem
        spec.append(dict(id=row['id'],Query=query,Visual=skin,queryHash=game.digest(source),
            skinHash=game.digest(game.host/'Content'/(skin[6:]+'.uasset')),
            location=row['locationUeCm'],basis=[row[a+'AxisUe'] for a in 'xyz'],scale=row['scale'],
            cutterVertices=verts.tolist(),cutterTriangles=faces.tolist()))
    game.write(out/'drift-source.json',spec)
    for phase in ('cut','check-cuts'):
        if not (out/(phase+'.json')).exists():editor('candidate_drift.py',phase)
    assert game.read(out/'cut.json')==game.read(out/'check-cuts.json')

def pack():
    spec=game.read(out/'drift-source.json')
    joint=out/'rock-joint'
    cuts=game.read(joint/'check-join.json')
    info=game.read(out/'reopen.json')
    current=game.read(game.base/'packaged-world/review.json')['actual']
    table=game.read(Path(current['path']))
    rows={r['id']:r for r in table['pieces']}
    root=rows['belt_mine/foundation574/rock00']
    root.update(asset=info['asset'],boundsUeCm=info['siteBoundsCm'])
    for p in spec:
        name=p['Query'].split('/')[-1]
        visual,query=[cuts[k+'-'+name] for k in ('Visual','Query')]
        assert max(abs(a-b) for x,y in zip(visual['box'],query['box']) for a,b in zip(x,y))<.03
        rows[p['id']].update(asset=query['asset'],visualAsset=visual['asset'])
    retired={'belt_mine/%03d'%n for n in range(13,19)}
    assert retired<=set(rows)
    table['pieces']=[r for r in table['pieces'] if r['id'] not in retired]
    table['instances']=len(table['pieces'])
    game.write(joint/'asset.json',info)
    if not (joint/'bundle/files.json').exists():
        game.bundle(joint,Path(info['asset'][6:]),'RockStation613JoinedCook',assembly=table,
                    extra_assets=[v['asset'] for v in cuts.values()])

def join():
    for phase in ('join','check-join'):
        if not (out/'rock-joint'/(phase+'.json')).exists():editor('candidate_drift.py',phase)
    assert game.read(out/'rock-joint/join.json')==game.read(out/'rock-joint/check-join.json')

def photograph(height):
    proof=game.read(out/'build/build.json')
    binary=out/'build'/game.exe.name
    assert proof['hostRestored'] and proof['testOnly'] and proof['sha']==game.digest(binary)
    game.capture('Cavern613',binary=binary,folder=out/str(height),bundle_dir=out/'rock-joint/bundle',height=height)

def observe_stop_request():
    processes=game.guard.guard.processes
    def checked():
        if (game.lab/'Automation/stop-shipping-acceptance').exists():raise RuntimeError('User stop requested')
        return processes()
    game.guard.guard.processes=checked

if __name__=='__main__':
    observe_stop_request()
    {'prepare':prepare,'admission':admission,'build':build,'cut':cut,'join':join,'pack':pack,
     'launch-build':lambda:build(out/'launch-channel'),
     'launch-create':lambda:editor('candidate_asset.py','launch-create'),
     'launch-reopen':lambda:editor('candidate_asset.py','launch-reopen'),
     'chaos':lambda:editor('candidate_chaos.py','chaos'),
     '720':lambda:photograph(720),'1080':lambda:photograph(1080)}[sys.argv[1]]()

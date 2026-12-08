"""Isolated ordinary client review for the C00 rim cut."""
from pathlib import Path
import sys
if __name__=='__main__' and sys.argv[1:]==['build']:
    # Load the normal packaging entry before the editor tools load their own shipping module.
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from UI298 import release
    release.OUT=release.E/'Environment669/normal'
    release.DEST=release.LAB/'Builds/Wayfarer-Playable-669'
    release.build(669,desktop_candidate=False)
    raise SystemExit

import numpy as np
from crew_module_review import game, import_and_reopen, observe_stop_request
from launch_channel import unpack
from Workflow import plan
import desktop_capture as voyage

out = game.lab/'Automation/Evidence/Environment669'
normal = out/'normal'
family = game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
pack = family/'candidate-c00-rim-notch-p0'
private = '/Game/Inspection669/SM_W04_Mine_RockMain_C00Notch'


def admit():
    delivery = game.read(family/'handoff-main669-c00-rim-notch.json')['deliver']
    manifest = pack/'SHA256SUMS.txt'
    assert game.digest(manifest)==delivery['sha256sums']=='543e88020d3ddd39389b8c50dbad0bdf7918a353d49851133bbb289e5fe3998a'
    files = {manifest}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha, name = line.split(maxsplit=1)
        path = (pack/name).resolve()
        assert path.is_relative_to(pack) and path not in files and game.digest(path)==sha
        files.add(path)
    assert len(files)==28 and files=={p for p in pack.rglob('*') if p.is_file()}
    spec=game.read(pack/'data/binding.json')
    report=game.read(pack/'data/build-report.json')
    fbx=pack/delivery['fbx']['path']
    source=game.lab.parent/report['source']['path']
    assert game.digest(source)==report['source']['sha256'] and game.digest(fbx)==delivery['fbx']['sha256']
    old,new=unpack(source),unpack(fbx)
    assert new['names']==old['names'] and len(new['tris'])==1318
    tri=old['tris']
    point=np.asarray(report['cut']['deepestPointRawCm'])
    # Closest point on each triangle is on an edge or inside its projected face.
    nearest=np.inf
    for a,b,c in tri:
        n=np.cross(b-a,c-a)
        n=n/np.linalg.norm(n)
        h=(point-a)@n
        projection=point-h*n
        for u,v in ((a,b),(b,c),(c,a)):
            t=np.clip(((point-u)@(v-u))/((v-u)@(v-u)),0,1)
            nearest=min(nearest,np.linalg.norm(point-u-t*(v-u)))
        if all(np.cross(v-u,projection-u)@n>=0 for u,v in ((a,b),(b,c),(c,a))):
            nearest=min(nearest,abs(h))
    nearest=nearest*spec['transform']['scale']/100
    layout=game.read(game.lab/'Content/World428/Data/environment571.json')
    row,=[r for r in layout['instances'] if r['id']=='C00']
    original=row['asset']
    assert all(row[k]==v for k,v in spec['transform'].items()) and 'visualAsset' not in row
    row['visualAsset']=private
    game.write(out/'environment-candidate.json',layout)
    game.write(out/'admission.json',dict(asset=private,original=original,fbx=str(fbx),fbxSHA=game.digest(fbx),
        manifestSHA=game.digest(manifest),files=len(files),counts=[1318],slots=new['names'],nearestOldSurfaceM=nearest))
    print('Nearest old surface from deepest sample (m):',nearest,flush=True)


def prepare():
    admit()
    game.guard.idle(game.host)
    import_and_reopen(out)
    normal.mkdir(exist_ok=True)
    mesh=game.host/'Content'/(private[6:]+'.uasset')
    code=game.lab/plan.SOURCE/'WayfarerRuntime/Private/WayfarerBeltEnvironment.cpp'
    files=[mesh,out/'environment-candidate.json',code,Path(__file__),game.lab/'Tools/Session370/capture.py',game.lab/'Tools/UI298/release.py']
    scope=plan.create(files,task='MAIN669',publish=True,impacts=['visual','audit'],baseline=out.parent/'Beacon666/normal/static.json',
        scope_review='Ordinary isolated build. Only C00 has a private display override. Compare original far-approach exposures.')
    game.write(normal/'acceptance-plan.json',scope)
    game.write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in voyage.states])


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action=='prepare': prepare()
    elif action in ('720','1080'):
        voyage.out,voyage.normal=out,normal
        voyage.capture(int(action))

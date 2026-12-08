"""MAIN411: frozen normal-only delta, reusing MAIN409 material and mesh identities."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=LAB/'Automation/Evidence/Exterior411'
HOST=LAB/'Automation/Work/Exterior411Assets'
OLDHOST=LAB/'Automation/Work/Exterior408Assets'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
P0=ART/'candidate-port-section-p0'
PACKAGE=ART/'candidate-port-section-p0r1'
OLD='08b721c73fd9a8e9c4de12f77aabf8d973ae2e0a1b1363b4bcb4efbd7a50ae40'
OLDOUT=LAB/'Automation/Evidence/Exterior409'
FOLDER='/Game/Exterior408'
PID='part_02487'
MESH='Content/Exterior408/Meshes/batch_013_part_02487.uasset'

def require(ok,message):
    if not ok:raise ValueError(message)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2),'utf-8')
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def inventory(root,digest):
    import re
    require(re.fullmatch('[0-9a-f]{64}',digest or ''),'Full frozen SHA required')
    require(sha(root/'SHA256SUMS.txt')==digest,'Frozen manifest differs')
    entries={}
    for line in (root/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        if not line.strip():continue
        name=line[64:].strip().removeprefix('*');p=(root/name).resolve()
        require(not Path(name).is_absolute() and p.is_relative_to(root.resolve()) and p.is_file(),'Unsafe/missing frozen entry')
        require(name not in entries and sha(p)==line[:64].lower(),'Duplicate/changed frozen file: '+name)
        entries[name]=line[:64].lower()
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    require(actual==set(entries)|{'SHA256SUMS.txt'},'Unlisted frozen files')
    return entries

def baseline():
    receipt=read(OLDOUT/'native'/OLD/'native-assets.json')
    require(receipt['reopened'] and receipt['candidateManifestSha256']==OLD,'MAIN409 native proof missing')
    require(all(sha(OLDHOST/p)==h for p,h in receipt['files'].items()),'Baseline isolated assets changed')
    return receipt

def inspect(digest):
    import numpy as np
    entries=inventory(PACKAGE,digest)
    require('fbx/part_02487.fbx' in entries,'One repaired shoulder FBX required')
    inventory(P0,OLD)
    reader=load('frozen409_fbx',P0/'source/k1_fbx.py')
    a=reader.batch_models(P0/'fbx/part_02487.fbx',wanted={PID})[PID]
    b=reader.batch_models(PACKAGE/'fbx/part_02487.fbx',wanted={PID})[PID]
    for key in ['V','corners','starts','sizes','mat']:
        require(np.array_equal(a[key],b[key]),'Normal repair changed '+key)
    require(a['slots']==b['slots'] and a['lcl']==b['lcl'],'Slots/transform changed')
    require(set(a['UV'])==set(b['UV']) and all(np.array_equal(a['UV'][k],b['UV'][k]) for k in a['UV']),'UV changed')
    require(a['N'].shape==b['N'].shape and np.all(np.isfinite(b['N'])),'Invalid normals')
    require(np.max(np.abs(np.linalg.norm(b['N'],axis=1)-1))<1e-3,'Normals not unit')
    src=LAB/'SourceData/FBX/batch_013.fbx'
    require(sha(src)=='e1112292e8e744e909c445b375d2def103bfe4b663108f5914b953da05034427','Original source changed')
    s=reader.batch_models(src,wanted={PID})[PID]
    key=lambda v:tuple(np.round(v,7))
    original={}
    for f,(start,n) in enumerate(zip(s['starts'],s['sizes'])):
        pts=s['V'][s['corners'][start:start+n]]
        original[tuple(sorted(key(p) for p in pts))]=(f,{key(p):s['N'][start+i] for i,p in enumerate(pts)})
    angle=lambda x,y:np.degrees(np.arccos(np.clip(np.sum(x*y,axis=-1)/(np.linalg.norm(x,axis=-1)*np.linalg.norm(y,axis=-1)),-1,1)))
    changed=np.flatnonzero(angle(a['N'],b['N'])>.01)
    require(len(changed)>0,'No effective normal repair')
    faces=np.repeat(np.arange(len(b['starts'])),b['sizes'])
    origin=np.asarray(next(p for p in read(LAB/'Automation/Evidence/Exterior406/source-index.json')['parts'] if p['id']==PID)['originUeCm'])
    repaired=set();max_source_error=0.
    for corner in changed:
        f=int(faces[corner]);start=b['starts'][f];n=b['sizes'][f]
        pts=b['V'][b['corners'][start:start+n]];center=pts.mean(0)*[100,-100,100]+origin
        require(np.all(center>=[-530,-430,215]) and np.all(center<=[-100,-350,310]),'Normal change outside E409 corner')
        match=original.get(tuple(sorted(key(p) for p in pts)))
        require(match is not None,'New/split face changed; engineering review required')
        err=float(angle(b['N'][corner],match[1][key(b['V'][b['corners'][corner]])]))
        require(err<=.01,'Changed corner differs from source normal')
        max_source_error=max(err,max_source_error);repaired.add(f)
    for sf,bf in [(1287,1280),(1288,1281),(1299,1292)]:
        st=b['starts'][bf];pts=b['V'][b['corners'][st:st+3]];match=original[tuple(sorted(key(p) for p in pts))]
        require(match[0]==sf,'MAIN410 source triangle identity changed')
        require(all(float(angle(b['N'][st+i],match[1][key(p)]))<=.01 for i,p in enumerate(pts)),'MAIN410 fault corner not restored')
    # Reused materials/other models remain exact; native clone copies only this fixed inventory.
    base=baseline()
    return dict(task='MAIN411',candidateManifestSha256=digest,files=len(entries)+1,
                changedCorners=len(changed),changedFaces=len(repaired),maxSourceNormalErrorDegrees=max_source_error,
                meshChanges=['normal/tangent basis only'],baseManifestSha256=OLD,
                reusedNativeFiles={p:h for p,h in base['files'].items() if p!=MESH},
                passed=True,testOnly=True,nativeExecuted=False,gpuVerified=False,installed=False)

def adapter(digest):
    a=load('port411_adapter',LAB/'Tools/Exterior408/material_adapter.py')
    old_validate=a.validate_spec
    a.HOST=HOST
    def validate(spec,current):
        require(current==digest and sha(PACKAGE/'SHA256SUMS.txt')==digest,'Repair identity changed')
        return old_validate(spec,OLD)
    a.validate_spec=validate
    a.source_file=lambda n:PACKAGE/n if n=='fbx/part_02487.fbx' else P0/n
    a.CHANNELS={'bc':('BaseColor',True,'TC_DEFAULT','SAMPLERTYPE_COLOR'),
                'orm':('ORM',False,'TC_MASKS','SAMPLERTYPE_MASKS')}
    return a

"""MAIN174 independent raw FBX review of Claude's socket-only supplement."""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import ast, struct, zlib, array, json, hashlib, math
import numpy as np
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
OLD=ART/'ART-GP-006-hullfix-main171/staging'
FIX=ART/'ART-GP-006-main172-fix/staging'
A2=OLD/'ART-GP-006A-haven-r2';A3=FIX/'ART-GP-006A-haven-r3';B2=OLD/'ART-GP-006B-haven-ring-r2'
OUT=E/'NativeCollision-20261026/socket-source-review.json'
assert not OUT.exists(), 'Keep previous evidence'
for p,names in [(E/'AgricultureLoop-20261025/review_art.py',{'parse_fbx','children','propmap'}),(E/'SurfaceRoutes-20261025/review_port_fix.py',{'mesh'})]:
    nodes=[n for n in ast.parse(p.read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name in names]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),globals())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
old,new=read(A2/'manifest.json'),read(A3/'manifest.json')
marker='SM_AGP006_Haven_Berth07Marker'
before=next(p for p in old['parts'] if p['id']==marker)
after=next(p for p in new['parts'] if p['id']==marker)
assert len(old['parts'])==len(new['parts'])==8
changes=[]
for a,b in zip(old['parts'],new['parts']):
    assert a['id']==b['id']
    if a['id']!=marker:assert a==b,a['id']
    else:
        keys={k for k in set(a)|set(b) if a.get(k)!=b.get(k)}
        assert keys<={'sockets','socketConvention','fbxSha256','lods'},keys
        changes=sorted(keys)
        assert a['lods'][0].keys()==b['lods'][0].keys()
        assert {k for k in a['lods'][0] if a['lods'][0][k]!=b['lods'][0][k]}=={'fbxSha256'}
f1=A2/before['fbxFile'];f2=A3/after['fbxFile']
o1,g1,v1,t1=mesh(f1);o2,g2,v2,t2=mesh(f2)
assert v1==v2 and t1==t2
assert list(children(g1,'PolygonVertexIndex')[0]['props'][0])==list(children(g2,'PolygonVertexIndex')[0]['props'][0])
rows=[]
for phase,f,obj in [('before',f1,o1),('after',f2,o2)]:
    nodes=parse_fbx(f);models=children(obj,'Model');mesh_node=next(x for x in models if x['props'][2]=='Mesh')
    assert np.allclose(propmap(mesh_node)['Lcl Rotation'],[0,0,180],atol=1e-6)
    connections=children(next(n for n in nodes if n['name']=='Connections'),'C')
    assert propmap(next(n for n in nodes if n['name']=='GlobalSettings'))['UnitScaleFactor']==[100.0]
    for name,expected in after['sockets'].items():
        n=next(x for x in models if x['props'][1].split('\0')[0]==name);props=propmap(n)
        assert any(c['props']==['OO',n['props'][0],mesh_node['props'][0]] for c in connections)
        pos=np.asarray(props['Lcl Translation'])*[100,-100,100]
        rot=np.deg2rad(props.get('Lcl Rotation',[0,0,0]));assert np.max(abs(rot[:2]))<1e-6
        front=np.asarray([math.cos(rot[2]),-math.sin(rot[2]),0]);up=np.array([0,0,1])
        error=float(np.linalg.norm(pos-expected['ueLocalCm']));dot=float(front@expected['facingUe'])
        # Same FBX-local coordinates, independent of the subsequent UE importer:
        # board max/min X faces point along +/-X; socket must lie 2cm outside.
        sign=1 if 'PosY' in name else -1;panel=max(sign*x[0] for x in v2)
        offset=sign*props['Lcl Translation'][0]-panel
        assert error<.01 and abs(offset-.02)<1e-5
        if phase=='after':assert dot>.99999
        elif sign<0:assert dot<-.99999
        rows.append(dict(phase=phase,name=name,rawRotationDeg=np.rad2deg(rot).tolist(),positionErrorCm=error,facingDot=dot,offsetFromBoardM=offset))
identity=[]
for folder in ('fbx','obj'):
    for f in (A3/folder).glob('*'):
        if f==f2:continue
        rel=f.relative_to(A3).as_posix();assert sha(f)==sha(A2/rel);identity.append(rel)
assert sha(A2/'data/collision_proposals.json')==sha(A3/'data/collision_proposals.json')
assert sha(A2/'data/collision_proposals.obj')==sha(A3/'data/collision_proposals.obj')
report=dict(task='MAIN174',passed=True,changedPartFields=changes,unchangedFiles=identity,markerVerticesEqual=True,markerPolygonIndicesEqual=True,
            collisionJsonAndObjByteIdentical=True,rawSockets=rows,rawGeometryVertices=len(v1),rawGeometryTriangles=len(t1),
            beforeSha256=sha(f1),afterSha256=sha(f2),manifestSha256=sha(A3/'manifest.json'),
            companionRecordInB=read(B2/'manifest.json').get('companionSlices'),
            limitation='Raw source correctness only; native import tested separately. Old companion record is context, not an installation dependency lock.')
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:report[k] for k in ('passed','rawGeometryVertices','rawGeometryTriangles','changedPartFields')},ensure_ascii=False))

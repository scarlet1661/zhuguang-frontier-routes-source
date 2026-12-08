"""Read-only candidate identity and new-geometry checks while the flight observer builds."""
import ast,hashlib,json,sys
from pathlib import Path
import numpy as np
L=Path(__file__).resolve().parents[2];W=L.parent;P=W/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p26-forward-liner';E=L/'Automation/Evidence/Route527'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools/Joints522'))
from check import mesh,K
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
expected='f80dc33ae96b4110e8824e8c98d84458498270b08bbb465de6c67438dd4c61e9';assert sha(P/'SHA256SUMS.txt')==expected
listed={}
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
 h,n=line.split(maxsplit=1);n=n.lstrip('*');p=(P/n).resolve();assert p.is_relative_to(P.resolve()) and sha(p)==h,n;listed[n]=h
assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(listed)|{'SHA256SUMS.txt'}
m=read(P/'manifest.json');assert sha(W/m['contract']['path'])==m['contract']['sha256'];ct=read(W/m['contract']['path'])
for r in ct['sources']:assert sha(Path(r['path']))==r['sha256'],r['path']
o,g,vs,ts=mesh(P/'fbx/SM_C03_ForwardLiner.fbx');assert len(ts)==156 and len(vs)==92 and np.isfinite(ts).all()
b=ct['main']['boundsCm'];lo=np.array([b[k][0] for k in ('x','y','z')]);hi=np.array([b[k][1] for k in ('x','y','z')]);assert ((vs>=lo-1e-4)&(vs<=hi+1e-4)).all()
raw=ts*[1,-1,1];cr=np.cross(raw[:,1]-raw[:,0],raw[:,2]-raw[:,0]);norm=np.linalg.norm(cr,axis=1);assert norm.min()>1e-5
ns=K.value(g.one('LayerElementNormal').one('Normals').props[0]).reshape(-1,3);ni=K.value(g.one('LayerElementNormal').one('NormalsIndex').props[0]);assert len(ni)==3*len(ts)
assert np.isfinite(ns).all() and np.allclose(np.linalg.norm(ns,axis=1),1,atol=1e-4)
alignment=(ns[ni].reshape(-1,3,3)*(cr/norm[:,None])[:,None,:]).sum(2);assert alignment.min()>.999
uvs=g.find('LayerElementUV');assert len(uvs)==2
for uv in uvs:assert np.isfinite(K.value(uv.one('UV').props[0])).all()
mats=o.find('Material');assert len(mats)==1 and b'mat_0028' in K.value(mats[0].props[1])
# Re-evaluate the already-reviewed P24 triangle intersection routine on this new FBX.
q=W/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p24-cockpit-joints/source/p24_exact.py'
tree=ast.parse(q.read_text('utf-8'));module=ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='tri_tri'],type_ignores=[])
scope=dict(np=np,EPS=1e-3);exec(compile(module,'reviewed-triangle-intersection','exec'),scope);intersections={}
for r in ct['sources']:
 p=Path(r['path'])
 if p.suffix!='.fbx':continue
 _,_,_,other=mesh(p);low=other.min(1);high=other.max(1);counts=dict(cross=0,coplanar=0,touch=0)
 for t in ts:
  for i in np.where(((high>=t.min(0)-.001)&(low<=t.max(0)+.001)).all(1))[0]:
   kind,_=scope['tri_tri'](t,other[i])
   if kind in counts:counts[kind]+=1
 assert counts['cross']==counts['coplanar']==0,(p.name,counts);intersections[p.name]=counts
out=dict(passed=True,packageSHA256SUMS=expected,files=len(listed)+1,triangles=len(ts),vertices=len(vs),bounds=[vs.min(0).tolist(),vs.max(0).tolist()],uvChannels=2,slot='mat_0028',minNormalWindingDot=float(alignment.min()),intersections=intersections,
 intersectionMethod='Previously reviewed author triangle-plane and coplanar-clipping routine, rerun on new FBX; not an independently implemented algorithm.',
 authorRayEvidence='Read only: five sampled views, not a continuous visibility proof.',remaining='Right-front triangle at X940-960 remains outside current contract; P26 does not close the entire cabin.',installed=False,unrealVerified=False,gpuVerified=False)
E.mkdir(parents=True,exist_ok=True);(E/'p26-cpu-review.json').write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+'\n').encode())
assert sha(P/'SHA256SUMS.txt')==expected
print(json.dumps(out,ensure_ascii=False))

"""Fixed frozen GP007-P2 CPU acceptance; no author code execution except vetted binary decoder."""
from pathlib import Path
import importlib,importlib.util,hashlib,json,sys,collections
import numpy as np
from PIL import Image
V=importlib.import_module('Verify-Interceptor221');L=V.LAB;A=V.ART.parent.parent/'ART-GP-007-interceptor-visual-v1/staging-p2';O=L/'Automation/Evidence/InterceptorP2-20261029';O.mkdir(exist_ok=True)
read=V.read;write=V.write;sha=V.sha
EXPECTED='da17ab6a61bf1ff9e1fc0fcfdabe8afa8522e60dbd416cad6b1137b30fbba557'
def receipt():
 assert sha(A/'SHA256SUMS.txt')==EXPECTED
 files={}
 for line in (A/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
  h,r=line.split(maxsplit=1);r=r.lstrip('*');p=(A/r).resolve();assert p.is_relative_to(A.resolve()) and r not in files and sha(p)==h;files[r]=h
 assert len(files)==75 and {p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
 rows=[s.rsplit('\t',1) for s in (A/'FILELIST.txt').read_text('utf-8-sig').splitlines()];assert len(rows)==74 and {p for p,n in rows}==set(files)-{'FILELIST.txt'} and all((A/p).stat().st_size==int(n) for p,n in rows)
 refs=read(A/'references.json');assert refs['P1']['sha256sums']==sha(V.ART/'SHA256SUMS.txt')
 for p,h in refs['P1']['files'].items():assert sha(V.ART/p)==h
 assert sha(V.ART.parent/'staging-p1-notes/SHA256SUMS.txt')==refs['notes']['sha256sums']
 assert sha(L/'Docs/ArtContracts/ART-GP-007-P2-visual-v1.json')==refs['contract']['sha256']
 return files
files=receipt();V.receipt();spec=importlib.util.spec_from_file_location('p2raw',V.ART/'source/g007_fbx.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
asm,old=V.geom();lods=read(A/'lod-mapping.json')['components'];bind=read(A/'material-bindings.json');boxes=read(V.ART/'collision-proposal.json')['boxes'];checks=[];meshes=[];counts=[0,0,0];unique=set();samples=0
ck=lambda n,b,d=None:checks.append(dict(name=n,passed=bool(b),detail=d))
ck('stable twelve IDs',set(lods)==set(asm['components']) and len(lods)==12)
for key,levels in lods.items():
 for li in range(3):
  s=levels['LOD'+str(li)];rel=s.get('fbx')
  if not rel:rel=levels[s['reuse']]['fbx']
  path=A/rel;unique.add(rel);m=raw.component(path);v=m['vertices'];t=m['triangles'];counts[li]+=len(t);tri=v[t]
  ck(f'{key} LOD{li} hash/count',sha(path)==s.get('sha256',sha(path)) and len(t)==s['triangles'])
  edges=collections.Counter(tuple(sorted((int(a),int(b)))) for face in t for a,b in zip(face,np.roll(face,-1)))
  ck(f'{key} LOD{li} manifold nondegenerate',all(n==2 for n in edges.values()) and np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).min()>1e-5)
  ck(f'{key} LOD{li} unit pivot',m['global']['UnitScaleFactor']==[1.] and np.allclose(m['lcl'].get('Lcl Translation',[0,0,0]),0) and np.allclose(m['lcl'].get('Lcl Rotation',[0,0,0]),[0,0,180]) and np.allclose(m['lcl'].get('Lcl Scaling',[1,1,1]),1))
  ck(f'{key} LOD{li} material name coverage',set(m['triMaterial'])==set(bind['components'][key]['LOD'+str(li)]) and set(m['materials'])<=set(bind['slots']))
  # Inspect UV corners from the actual FBX, not only the author's texture report.
  top,_=raw.parse_fbx(path);geo=raw.find(raw.find(top,'Objects')[0][2],'Geometry')[0];uvlayer=raw.find(geo[2],'LayerElementUV')[0][2];uv=np.array(raw.find(uvlayer,'UV')[0][1][0]).reshape(-1,2)
  ck(f'{key} LOD{li} finite atlas UV',np.isfinite(uv).all() and uv.min()>=-1e-6 and uv.max()<=1.000001)
  world=v*[1,-1,1]+asm['components'][key]['localTransform']['translationCm'];ov=old[key]['world']
  ck(f'{key} LOD{li} original envelope',np.all(world.min(0)>=ov.min(0)-.0001) and np.all(world.max(0)<=ov.max(0)+.0001))
  if li==2 or key.startswith('weapon_door') or key=='weapon_barrels':
   ck(f'{key} LOD{li} frozen functional geometry',v.shape==old[key]['vertices'].shape and np.allclose(v,old[key]['vertices'],atol=.0001,rtol=0) and np.array_equal(t,old[key]['triangles']))
  w=np.array([(i/12,j/12,1-(i+j)/12) for i in range(13) for j in range(13-i)]);pts=np.einsum('ki,tij->tkj',w,world[t]).reshape(-1,3);inside=np.zeros(len(pts),bool)
  for b in boxes:
   if key in b['covers']:
    axes=np.array([b['axes'][a] for a in ('x','y','z')]).T;inside|=np.all(np.abs((pts-b['centreCm'])@axes)<=np.array(b['halfExtentCm'])+.001,axis=1)
  samples+=len(pts);ck(f'{key} LOD{li} closed collision coverage',bool(inside.all()),dict(samples=len(pts),miss=int((~inside).sum())))
  meshes.append(dict(id=key,lod=li,file=path.name,sha256=sha(path),triangles=len(t),slots=sorted(set(m['triMaterial'])),translationCm=asm['components'][key]['localTransform']['translationCm'],boundsCm=[(v*[1,-1,1]).min(0).tolist(),(v*[1,-1,1]).max(0).tolist()]))
textures=[]
for kind,s in bind['textureSets']['T_GP007'].items():
 p=A/s['path'];im=Image.open(p);arr=np.asarray(im);ck(kind+' texture matches contract',sha(p)==s['sha256'] and list(im.size)==s['size']==[2048,2048]);textures.append(dict(kind=kind,file=p.name,mode=im.mode,sha256=sha(p),suggest=s['ueSuggest']))
ck('three authored triangle totals',counts==[2600,1782,880],counts);ck('30 FBX with explicit moving reuse',len(unique)==30);ck('opaque single-sided defaults',all(x['blendMode']=='Opaque' and not x['twoSided'] for x in bind['slots'].values()));ck('emission default disabled',bind['slots']['M_GP007_Exhaust']['emissive']['gain']==0)
r=dict(task='MAIN223-P2',passed=all(c['passed'] for c in checks),checks=checks,meshRows=meshes,triangles=counts,collisionSamples=samples,textures=textures,manifestSha256=EXPECTED,files=files,unrealVerified=False,gpuVerified=False,installed=False)
write(O/'cpu-review.json',r);assert receipt()==files
print(json.dumps(dict(passed=r['passed'],checks=len(checks),triangles=counts,collisionSamples=samples,failed=[c for c in checks if not c['passed']]),ensure_ascii=False))

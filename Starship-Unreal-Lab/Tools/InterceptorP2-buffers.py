"""Compare every imported triangle and UV against frozen P2 FBX; native float precision only."""
from pathlib import Path
import importlib,importlib.util,json,ast,math
import numpy as np
V=importlib.import_module('Verify-Interceptor221');L=V.LAB;A=V.ART.parent.parent/'ART-GP-007-interceptor-visual-v1/staging-p2';O=L/'Automation/Evidence/InterceptorP2-20261029';R=V.read(O/'native-run.json');H=Path(R['host']);cpu=V.read(O/'cpu-review.json');checks=[];metrics=[]
sp=importlib.util.spec_from_file_location('p2raw',V.ART/'source/g007_fbx.py');raw=importlib.util.module_from_spec(sp);sp.loader.exec_module(raw)
text=(L/'Tools/Interceptor221-geometry.py').read_text('utf-8');tree=ast.parse(text);f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='source_normals');exec(compile(ast.Module(body=[f],type_ignores=[]),'vetted normal reader','exec'))
def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
seen=set()
for row in cpu['meshRows']:
 fn=row['file']
 if fn in seen:continue
 seen.add(fn);p=A/'fbx'/fn;m=raw.component(p);j=V.read(H/('reload-'+p.stem+'-render.json'));v=np.array(j['verticesCm']);t=np.array(j['triangles']).reshape(-1,3);tr=v[t];ref=m['vertices'][m['triangles']]*[1,-1,1]
 dist=np.linalg.norm(tr.mean(1)[:,None,:]-ref.mean(1)[None,:,:],axis=-1);match=dist.argmin(1);ck(fn+' bijective faces',len(set(match))==len(ref) and dist.min(1).max()<.001,float(dist.min(1).max()))
 corner=np.linalg.norm(tr[:,:,None,:]-ref[match,None,:,:],axis=-1).argmin(2);ve=np.take_along_axis(np.linalg.norm(tr[:,:,None,:]-ref[match,None,:,:],axis=-1),corner[:,:,None],2).max();ck(fn+' vertices and pivots',ve<.001,float(ve))
 normals=np.array(j['normals'])[t];sn=source_normals(p)[match];sn=np.take_along_axis(sn,corner[:,:,None],1);ne=float(np.linalg.norm(normals-sn,axis=-1).max());ck(fn+' authored normals quantized only',ne<=math.sqrt(3)/254+1e-5,ne)
 top,_=raw.parse_fbx(p);g=raw.find(raw.find(top,'Objects')[0][2],'Geometry')[0];layer=raw.find(g[2],'LayerElementUV')[0][2];uv=np.array(raw.find(layer,'UV')[0][1][0]).reshape(-1,2);idx=np.array(raw.find(layer,'UVIndex')[0][1][0]);ids=raw.find(g[2],'PolygonVertexIndex')[0][1][0];poly=[];faces=[]
 for pv,x in enumerate(ids):
  poly.append(uv[idx[pv]])
  if x<0:faces.extend([[poly[0],poly[k],poly[k+1]] for k in range(1,len(poly)-1)]);poly=[]
 u=np.array(faces)[match];u=np.take_along_axis(u,corner[:,:,None],1);u[:,:,1]=1-u[:,:,1];err=float(np.abs(np.array(j['uvs'])[t]-u).max());ck(fn+' UV within half precision 0.0005',err<.0005,err)
 got=[]
 for z in j['sections']:got.extend([z['material']]*z['triangles'])
 ck(fn+' per-face named material',all(n==m['triMaterial'][int(i)] for n,i in zip(got,match)))
 metrics.append(dict(file=fn,maxVertexErrorCm=float(ve),maxNormalError=ne,maxUvError=err))
r=dict(task='MAIN223-P2',passed=all(x['passed'] for x in checks),checks=checks,meshes=metrics);V.write(O/'native-buffers.json',r);print(json.dumps(dict(passed=r['passed'],failed=[x for x in checks if not x['passed']],meshes=len(metrics)),ensure_ascii=False))

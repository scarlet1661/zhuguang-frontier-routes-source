"""Read frozen assets; independent geometry/texture checks write only engineering evidence."""
import ast,collections,hashlib,json,math,struct,sys,zlib
from pathlib import Path
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Repair400'
ART=ROOT/'Starship-Interior/artifacts/gameplay-art'
P=ART/'ART-GP-012-service-tools-v1/staging-p0';IC=ART/'ART-ICON-REPAIR-01-v1/staging-p0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Reuse only the already-reviewed binary parser, not the author's top-level writer.
tree=ast.parse((P/'source/st_check.py').read_text('utf8'))
functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('parse_fbx','find','child','arr','props70','load')]
env=dict(np=np,struct=struct,zlib=zlib)
exec(compile(ast.Module(body=functions,type_ignores=[]),'frozen-fbx-reader','exec'),env)
rows=[];totals=[0,0,0]
for p in sorted((P/'fbx').glob('*.fbx')):
 d=env['load'](str(p));v=d['V'];f=np.array(d['polys']);t=v[f]
 assert f.ndim==2 and f.shape[1]==3 and np.isfinite(v).all()
 cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1)
 edges=collections.Counter(tuple(sorted((int(q[k]),int(q[(k+1)%3])))) for q in f for k in range(3))
 assert d['usf']==1 and np.allclose(d['rot'],[0,0,180],atol=.00001) and d['tr']==[0,0,0] and d['sc']==[1,1,1]
 assert d['materials']==['M_ServiceTools_Shell','M_ServiceTools_Detail'] and set(d['mi'])<={0,1}
 assert min(area)>0.0001 and all(n==2 for n in edges.values())
 assert np.all((cross[:,None,:]*d['N'].reshape(-1,3,3)).sum(2)>=0)
 assert np.isfinite(d['UV']).all() and d['UV'].min()>=-1e-6 and d['UV'].max()<=1+1e-6
 lod=int(p.stem[-1]);totals[lod]+=len(f)
 rows.append(dict(path=str(p),sha256=sha(p),triangles=len(f),bounds=[v.min(0).tolist(),v.max(0).tolist()],closed=True,degenerate=0,slotNames=d['materials']))
assert len(rows)==12 and totals==[3736,2060,1068]
textures=[]
for p in sorted((P/'textures').glob('*.png')):
 im=Image.open(p);assert im.size==(1024,1024)
 textures.append(dict(path=str(p),sha256=sha(p),mode=im.mode))
assert len(textures)==3
icons=[]
for p in sorted((IC/'png').rglob('*.png')):
 im=Image.open(p);a=np.array(im)
 assert im.mode=='RGBA' and im.width==im.height and im.width in (32,48,64)
 assert not a[:2,:,3].any() and not a[-2:,:,3].any() and not a[:,:2,3].any() and not a[:,-2:,3].any()
 visible=a[:,:,3]>0;assert visible.any() and np.all(a[:,:,:3][visible]==255)
 icons.append(dict(path=str(p),sha256=sha(p),size=im.width,transparentBorder=2))
assert len(icons)==9
out=dict(passed=True,scope='CPU resource identity and independent raw FBX/channel checks; not native import or GPU',tools=rows,triangles=totals,textures=textures,icons=icons,unrealVerified=False,gpuVerified=False,installed=False)
(E/'author-cpu.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
print(dict(passed=True,fbx=len(rows),triangles=totals,icons=len(icons)))

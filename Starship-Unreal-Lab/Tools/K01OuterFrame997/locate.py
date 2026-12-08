from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path('Tools').resolve()))
from K01ShingleEdge996 import model as m
from mathutils import Vector
a=m.a; folder=a.pump.ev/'K01ShingleSeal996/model'
row=a.pump.read(folder/'manifest.json')['parts'][m.key]; raw=m.io.source.batch_models(folder/row['fbx'],{m.key})[m.key]; surf=m.io.read_surface(raw,100,np.array(row['pivotCm'])); tri=np.asarray(surf.faces)[:,:,:3]; tree=a.pump.tree(tri)
E=np.array([-365,1450,365]);F=m.io.norm(np.array([-575,610,150])-E);R=m.io.norm(np.cross([0,0,1],F));U=np.cross(F,R)
fl=960/np.tan(np.deg2rad(63/2))
for y in (441,443,445,447,449,451,453):
 rowids=[]
 for x in range(495,558,2):
  hit,_,i,_=tree.ray_cast(Vector(E),Vector(F+(x-960)/fl*R+(540-y)/fl*U),4000)
  if i is not None: rowids.append(i)
 print(y,rowids)
for i in (8170,8217,8220,8945,9209,27546):
 print(i,np.round(tri[i],1).tolist())
from collections import Counter
form=a.shell.Form(1,raw['slots'])
form.rim()
lookup={tuple(sorted(map(tuple,np.round(t,2)))):i for i,t in enumerate(tri)}
ids=[lookup.get(tuple(sorted(map(tuple,np.round(np.asarray(t)[:,:3],2)))),-1) for t in form.sheet.faces]
print('matched',Counter(i//1000 for i in ids))

"""Map the actual pillar camera to native triangles, interpolated normals and cooked finish UVs."""
import json
import struct
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

here=Path(__file__).resolve().parents[3]
ev=here/'Automation/Evidence/K01HelmIntegration';native=ev/'native-r20'
out=ev/'craft-r21/tray-inspection';out.mkdir(parents=True,exist_ok=True)
objects=json.loads((native/'source-map.json').read_bytes())['objects']
materials={v['code']:k for k,v in json.loads((native/'materials-source.json').read_bytes()).items()}
mods={r['asset'].split('.')[-1]:r['name'] for r in json.loads((native/'runtime.json').read_bytes())['modules']}
file=native/'K01-helm.glb'
with file.open('rb') as f:
    f.seek(12);n,_=struct.unpack('<I4s',f.read(8));doc=json.loads(f.read(n));f.read(8);blob=np.memmap(file,dtype='u1',offset=f.tell(),mode='r')

def accessor(i):
    a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];width={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
    return np.frombuffer(blob,{5126:'<f4',5125:'<u4'}[a['componentType']],a['count']*width,
                         v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,width)

ordered={}
for m in doc['meshes']:
    for p in m['primitives']:
        key=materials[doc['materials'][p['material']]['name']];attr=p['attributes']
        ordered[mods[m['name']],key]=(accessor(attr['POSITION'])[:,[0,2,1]]*100,accessor(attr['NORMAL'])[:,[0,2,1]],
                                     accessor(attr['TEXCOORD_1']),accessor(p['indices']).reshape(-1,3))
ps=[];ns=[];us=[];tags=[];names=[]
for ob in objects:
    low,high=np.asarray(ob['nativeBounds'])
    if np.any(low>[940,266,190]) or np.any(high<[555,-266,42]):continue
    for name,start,count in ob['primitiveRanges']:
        p,n,u,ix=ordered[ob['module'],name];ix=ix[start:start+count]
        ps.append(p[ix]);ns.append(n[ix]);us.append(u[ix]);tags.extend([len(names)]*count)
        names.append([ob['object'],name]);
ps,ns,us=map(np.concatenate,(ps,ns,us));tags=np.asarray(tags)
tree=BVHTree.FromPolygons(ps.reshape(-1,3),np.arange(len(ps)*3).reshape(-1,3),all_triangles=True)
rows=[]
for side in (1,-1):
    eye=np.array([556.21,side*138.65,167.70]);f=np.array([646.19,side*167.98,135.40])-eye;f/=np.linalg.norm(f)
    r=np.cross([0,0,1],f);r/=np.linalg.norm(r);up=np.cross(f,r);scale=np.tan(np.deg2rad(57)/2)/960
    for y in range(252,957,3):
        for xr in range(735,1437,3):
            x=xr if side>0 else 1919-xr
            d=f+scale*((x+.5-960)*r+(540-y-.5)*up);pt,_,i,_=tree.ray_cast(Vector(eye),Vector(d))
            if pt is None:continue
            edge=ps[i,1:]-ps[i,0];w=np.linalg.lstsq(edge.T,np.asarray(pt)-ps[i,0],rcond=None)[0];b=np.r_[1-w.sum(),w]
            normal=b@ns[i];normal/=np.linalg.norm(normal)+1e-10
            rows.append([x,y,tags[i],*(b@us[i]),*normal,*pt,side])
np.save(out/'front-tray-samples.npy',np.array(rows,dtype=np.float32))
(out/'triangle-material-names.json').write_text(json.dumps(names,ensure_ascii=False),encoding='utf8')
print(len(rows),len(ps))

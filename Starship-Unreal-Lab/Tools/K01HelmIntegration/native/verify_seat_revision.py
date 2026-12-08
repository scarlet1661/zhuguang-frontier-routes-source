"""Compare expanded triangles so extra textile coordinates cannot hide a geometry change."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np


def primitives(path):
    raw=path.read_bytes();length=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+length]);data=memoryview(raw)[28+length:]
    def array(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        width={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        dtype={5126:'<f4',5125:'<u4'}[a['componentType']]
        return np.frombuffer(data,dtype=dtype,count=a['count']*width,offset=v['byteOffset']).reshape(-1,width)
    for mesh in doc['meshes']:
        for part in mesh['primitives']:
            index=array(part['indices']).reshape(-1)
            material=doc['materials'][part['material']]['name']
            yield mesh['name'],material,len(index)//3,{key:hashlib.sha256(array(i)[index].tobytes()).hexdigest()
                                                        for key,i in part['attributes'].items()}


old,new=map(Path,sys.argv[1:3]);changed=[];unused_uv=[];triangles=0;sections=0
materials=json.loads((old/'material-plan.json').read_bytes())
for a,b in zip(primitives(old/'K01-helm.glb'),primitives(new/'K01-helm.glb'),strict=True):
    if a[:3]!=b[:3]:raise ValueError(f'Section moved or changed count: {a[:3]} {b[:3]}')
    for key in ('POSITION','NORMAL','TEXCOORD_1'):
        if a[3][key]!=b[3][key]:raise ValueError(f'{a[0]}, {a[1]}: {key}')
    if a[3]!=b[3]:
        if a[1].startswith('M_K01_upholstery_') and set(b[3])-set(a[3])=={'TEXCOORD_2'}:
            changed.append({'module':a[0],'cloth':a[1],'triangles':a[2]})
        else:
            delta={k for k in set(a[3])|set(b[3]) if a[3].get(k)!=b[3].get(k)}
            # The generated UV of two procedural stock paint layers can vary
            # on re-evaluation. Those shaders take all maps from UV1.
            m=materials[a[1]]
            if delta!={'TEXCOORD_0'} or any(k in m for k in ('emitMap','baseMap','ormMap','normalMapGL','normalDX')) or m['source'].startswith('Footwell'):raise ValueError(a[:2])
            unused_uv.append({'module':a[0],'material':m['source']})
    sections+=1;triangles+=a[2]
report={'positionNormalAndTileUVByteIdenticalTriangles':triangles,'sections':sections,'sectionsWithTailoredFabricUVAndNap':changed,'unusedPrimaryUVChangedOnReevaluation':unused_uv}
(new/'geometry-equivalence.json').write_text(json.dumps(report,indent=1),encoding='utf8')
print('Confirmed',triangles,'triangles;',len(changed),'PBR-only textile sections')

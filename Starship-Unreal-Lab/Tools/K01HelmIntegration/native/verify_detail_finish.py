"""Compare the evaluated and indexed glTF face corners across a finish-only iteration."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np


def snapshot(directory):
    detail=directory/'detail'
    src=json.loads((detail/'source-map.json').read_bytes())
    slots=json.loads((detail/'materials-source.json').read_bytes())
    groups=json.loads((detail/'runtime.json').read_bytes())['modules']
    names={g['asset'].split('.')[-1]:g['name'] for g in groups}
    finishes={v['code']:k for k,v in slots.items()}
    raw=(detail/'K01-helm.glb').read_bytes()
    size=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+size]);data=memoryview(raw)[28+size:]
    def array(idx):
        a=doc['accessors'][idx];v=doc['bufferViews'][a['bufferView']]
        dtype={5125:'<u4',5126:'<f4'}[a['componentType']]
        width={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        return np.frombuffer(data,dtype=dtype,count=a['count']*width,offset=v['byteOffset']).reshape(-1,width)
    primitives={}
    for m in doc['meshes']:
        for p in m['primitives']:
            finish=finishes[doc['materials'][p['material']]['name']]
            attributes=np.concatenate([array(p['attributes'][k]) for k in ['POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1']],axis=1)
            primitives[(names[m['name']],finish)]=(array(p['indices']).reshape(-1,3),attributes)
    result={}
    for obj in src['objects']:
        all_faces=[];by_material={}
        for finish,start,count in obj['primitiveRanges']:
            idx,vertices=primitives[(obj['module'],finish)]
            faces=vertices[idx[start:start+count]]
            all_faces.extend(faces)
            by_material[finish]={row.tobytes() for row in faces}
        # Face order may change when switching material slots; retain loop order
        # and winding for each face plus all multiplicities, with no tolerances.
        result[obj['object']]=(len(all_faces),hashlib.sha256(b''.join(sorted(f[:,:3].tobytes() for f in all_faces))).hexdigest(),
                               hashlib.sha256(b''.join(sorted(f.tobytes() for f in all_faces))).hexdigest(),by_material)
    return result


old_dir,new_dir=map(Path,sys.argv[1:3]);old=snapshot(old_dir);new=snapshot(new_dir)
if old.keys()!=new.keys():raise ValueError('The sets of editable source parts differ.')
parts={};total=0
for name in sorted(old):
    n,pos,surf,finishes=old[name];m,pos2,surf2,updated=new[name]
    if (n,pos,surf)!=(m,pos2,surf2):raise ValueError(f'Source face geometry or shading changed: {name}')
    reassigned=sum(len(rows-updated.get(key,set())) for key,rows in finishes.items())
    parts[name]={'triangles':n,'positionsSHA256':pos,'withNormalsAndUVSHA256':surf,'changedFinishFaces':reassigned}
    total+=reassigned
report={'from':str(old_dir.resolve()),'to':str(new_dir.resolve()),'objects':len(parts),'allFaceCoordinatesBitIdentical':True,
        'allTriangleWindingNormalsAndUVsBitIdentical':True,'changedFinishFaces':total,'details':parts}
(new_dir/'geometry-finish-equivalence.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k not in ('from','to','details')},indent=1))

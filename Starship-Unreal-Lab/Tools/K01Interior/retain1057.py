"""Compare individual meshes across regrouped GLB primitives, including all per-corner attributes."""
import hashlib,json,struct,sys
import numpy as np
from accept1038 import root,read,sha

def fingerprints(p, attributes=None):
    blob=(p/'K01-helm.glb').read_bytes()
    size,=struct.unpack_from('<I',blob,12)
    doc=json.loads(blob[20:20+size])
    data=memoryview(blob)[28+size:]
    def accessor(i):
        a=doc['accessors'][i]
        view=doc['bufferViews'][a['bufferView']]
        assert not view.get('byteStride') and 'sparse' not in a
        n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
        return np.frombuffer(data,dtype,count=n*a['count'],offset=view.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
    objects=read(p/'source-map.json')['objects']
    material={v['code']:k for k,v in read(p/'materials-source.json').items()}
    module={r['asset'].rsplit('.',1)[-1]:r['name'] for r in read(p/'runtime.json')['modules']}
    parts={}
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            key=module[mesh['name']],material[doc['materials'][prim['material']]['name']]
            assert key not in parts
            parts[key]=(accessor(prim['indices']).flatten(),{k:accessor(i) for k,i in prim['attributes'].items()})
    result={}
    for ob in objects:
        h=hashlib.sha256()
        for mat,start,count in ob['primitiveRanges']:
            ids,attr=parts[ob['module'],mat]
            corners=ids[start*3:(start+count)*3]
            assert len(corners)==3*count
            h.update(mat.encode())
            for key in sorted(attr if attributes is None else attributes):
                h.update(key.encode())
                h.update(attr[key][corners].tobytes())
        result[ob['object']]=h.hexdigest()
    return result

if __name__=='__main__':
    p=root/sys.argv[1]
    old=p.with_name(p.name[:-3])
    a,b=fingerprints(old),fingerprints(p)
    changed=sorted(k for k in a.keys() & b.keys() if a[k]!=b[k])
    report=dict(before=sha(old/'K01-helm.glb'),after=sha(p/'K01-helm.glb'),same=len(a.keys()&b.keys())-len(changed),
                changed=changed,added=sorted(b.keys()-a.keys()),removed=sorted(a.keys()-b.keys()))
    (p/'retained-corners.json').write_text(json.dumps(report,indent=1),encoding='utf8')
    print(report['same'],'kept;',len(changed),'changed;',len(report['added']),'added;',len(report['removed']),'removed',changed[:6])

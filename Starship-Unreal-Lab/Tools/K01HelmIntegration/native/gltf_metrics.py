"""Count negligible-area triangles in each exported module before Unreal import."""
import json,struct,sys
from pathlib import Path
import numpy as np

def measure(out):
    glb=(out/'K01-helm.glb').read_bytes();size=struct.unpack_from('<I',glb,12)[0]
    doc=json.loads(glb[20:20+size]);data=memoryview(glb)[28+size:]
    def array(index,dtype,width):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        return np.frombuffer(data,dtype=dtype,count=a['count']*width,offset=v['byteOffset']).reshape(-1,width)
    tiny={}
    for m in doc['meshes']:
        n=0
        for primitive in m['primitives']:
            points=array(primitive['attributes']['POSITION'],'<f4',3)*100
            t=points[array(primitive['indices'],'<u4',1).reshape(-1,3)]
            area2=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
            n+=int((area2<.0001).sum())
        tiny[m['name']]=n
    (out/'degenerate-source.json').write_text(json.dumps(tiny,indent=1),encoding='utf8')
if __name__=='__main__':measure(Path(sys.argv[1]))

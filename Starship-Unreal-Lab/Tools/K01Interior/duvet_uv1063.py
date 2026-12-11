"""Audit the sewn pattern and quantify tessellation changes after bending a blanket."""
from pathlib import Path
import bpy, json, numpy as np
new=bpy.data.objects['H18 | Sleep | duvet']
folder=Path(bpy.data.filepath).parent
src=folder.with_name(folder.name[:-3])
base=next(src.glob('K01-HAB-*.blend'))
with bpy.data.libraries.load(str(base),link=False) as (available,loaded):
    loaded.objects=[new.name]
old=loaded.objects[0]
def data(obj):
    m=obj.data
    m.calc_loop_triangles()
    vertices=np.empty(len(m.loops),dtype=np.int32)
    m.loops.foreach_get('vertex_index',vertices)
    uv=np.empty(2*len(m.loops),dtype=np.float32)
    m.uv_layers.active.data.foreach_get('uv',uv)
    tris=np.array([list(t.loops) for t in m.loop_triangles])
    faces=np.array([t.polygon_index for t in m.loop_triangles])
    return vertices,uv,tris,faces
a,u,t,f=data(old)
b,v,r,g=data(new)
assert np.array_equal(a,b) and np.array_equal(f,g) and np.array_equal(u,v)
changed=sorted(set(int(i) for i in f[np.any(t!=r,axis=1)]))
report=dict(equalAuthoredUV=True,loops=len(a),changedTessellationFaces=changed,
            changedTriangles=int(np.any(t!=r,axis=1).sum()),triangles=len(t))
(folder/'cloth-uv.json').write_text(json.dumps(report))
print({k:v for k,v in report.items() if k!='changedTessellationFaces'},len(changed))

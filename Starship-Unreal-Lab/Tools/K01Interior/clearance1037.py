"""Audit crossings between different new assemblies, in original Blender space."""
import json,sys,bpy
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
p=Path(bpy.data.filepath).parent
meta=json.loads((p/'changes.json').read_bytes())
rows=meta['changes'][meta['retained']:]
lo=np.array([r['boundsMin'] for r in rows])
hi=np.array([r['boundsMax'] for r in rows])
def bvh(i):
    if i not in meshes:
        obj=bpy.data.objects[rows[i]['object']]
        meshes[i]=BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],[f.vertices[:] for f in obj.data.polygons])
    return meshes[i]
fabrics=set(meta.get('textileLibrary',{}).get('added',[]))
if fabrics:
    assert len(fabrics)==4 and fabrics<={r['object'] for r in rows}
meshes={}
hits=[];tested=0
for i,a in enumerate(rows):
    for j in np.flatnonzero(((np.minimum(hi[:i],hi[i])-np.maximum(lo[:i],lo[i]))>.003).all(axis=1)):
        # The four pieces of bedding share Sleep. Check them against one another
        # and the bedside fittings as well as other zones.
        if a['zone']==rows[j]['zone'] and a['zone'] not in ('Cold leaf','Cold liner','Dining','DiningFactory9','DiningFactory8') and not (a['object'] in fabrics or rows[j]['object'] in fabrics):continue
        tested+=1
        intersections=bvh(i).overlap(bvh(j))
        if intersections:hits.append([a['object'],rows[j]['object'],len(intersections)])
print('INTER-ZONE',tested,hits[:5])
(p/'inter-zone.json').write_text(json.dumps(dict(model=meta['modelSHA256'],checked=len(rows),broadPhasePairs=tested,textileCount=len(fabrics),contacts=hits),indent=1))


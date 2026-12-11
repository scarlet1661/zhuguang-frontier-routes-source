"""Measure installed contacts using the unmodified client rail and unshrunk Blender surfaces."""
import bpy,json,sys
from mathutils.bvhtree import BVHTree
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from surface1030 import transforms
here=Path(bpy.data.filepath).parent
p=here.parent.with_name('K01Interior1031')/'proberail-M02R2-H05R2-C02/geometry.json'
item=next(o for o in json.loads(p.read_bytes())['items'] if o['queryId']=='part_01415')
v=transforms(item)
bar=BVHTree.FromPolygons(v.tolist(),np.array(item['lod0Indices']).reshape(-1,3).tolist(),all_triangles=True)
def mesh(name):
    ob=bpy.data.objects[name]
    verts=[tuple(ob.matrix_world@v.co) for v in ob.data.vertices]
    verts=[(x,-y,z) for x,y,z in verts]
    ob.data.calc_loop_triangles()
    faces=[tuple(t.vertices) for t in ob.data.loop_triangles]
    tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    return verts,faces,tree
trial='--test-drape' in sys.argv
if trial:
    if '--warp' in sys.argv:
        from drape1049 import warp
        grid={'rows':214,'columns':41}
        for i,n in enumerate(('folded towel','overlocked selvedges')):
            ob=bpy.data.objects['H22 | Rail towel | '+n]
            print(n,warp(ob,grid,i))
    else:
        from drape1048 import drape
        for ob in bpy.data.objects:
            if ob.name.startswith('H22 | Rail towel |'):print(ob.name,drape(ob))
out={}
for k in ('H22 | Rail towel | folded towel','H22 | Rail towel | overlocked selvedges','H22 | Sleep curtain | tied curtain'):
    pos,tri,t=mesh(k)
    selfpairs=sum(1 for a,b in t.overlap(t) if a<b and set(tri[a]).isdisjoint(tri[b]))
    out[k]={'self':selfpairs}
    if selfpairs:
        bad=[(a,b) for a,b in t.overlap(t) if a<b and set(tri[a]).isdisjoint(tri[b])]
        vertices=np.array(pos)[np.array(tri)[np.array(bad).flatten()]]
        out[k]['crossingExtent']=[f(vertices.reshape(-1,3),0).tolist() for f in (np.min,np.max)]
    if 'towel' in k:
        out[k].update(railHits=len(t.overlap(bar)),minToBarCm=min(bar.find_nearest(v)[-1] for v in pos if v[2]>90))
        if 'folded towel' in k:body=t
        else:
            errors=[body.find_nearest(q)[3] for i,q in enumerate(pos) if i%6 in (0,5)]
            out[k].update(maxSeamGapCm=max(errors),seamAnchors=len(errors))
            if '--warp' in sys.argv or '48B3R' in here.name:assert max(errors)<.003,max(errors)
    else:
        for nm in ('waist tab','belt back','tab return','tab return.001'):
            points,f,q=mesh('H14 | Sleep | '+nm)
            gap=min(q.find_nearest(v)[-1] for v in pos if 152<=v[2]<=161)
            out[k][nm]={'gapCm':gap,'hits':len(q.overlap(t))}
if not trial and '--test-only53' not in sys.argv:
    (here/'cloth-fit.json').write_text(json.dumps(out,indent=1),encoding='utf8')
print(json.dumps(out))
assert not any(d['self'] or d.get('railHits') for d in out.values())

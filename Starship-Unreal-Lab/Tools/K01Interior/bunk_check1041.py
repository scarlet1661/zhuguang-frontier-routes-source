"""Probe cloth clearance to factory headboard components in ship coordinates."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from surface1030 import load_meshes,transforms
p=Path(bpy.data.filepath).parent
root=p.parent
refs=load_meshes(root.with_name('K01Interior1030'))
for q in [root/'probe37-M02R2-H08R3DHab14F-C02/geometry.json',root/'utensil-M02R2-H07R2-C02/geometry.json']:
    for it in json.loads(q.read_bytes())['items']:
        if it.get('visible') and it.get('lod0Indices'):refs[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
out={}
for key in ['pillowcase','duvet']:
    o=bpy.data.objects['H18 | Sleep | '+key]
    points=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])*[1,-1,1]
    o.data.calc_loop_triangles()
    ix=[tuple(f.vertices) for f in o.data.loop_triangles]
    obj=BVHTree.FromPolygons(points.tolist(),ix,all_triangles=True)
    selfhits=sum(1 for i,j in obj.overlap(obj) if i<j and not set(ix[i]).intersection(ix[j]))
    for i,j in obj.overlap(obj):
        if i<j and not set(ix[i]).intersection(ix[j]):print(key,ix[i],ix[j],points[list(ix[i]+ix[j])].round(5).tolist())
    out[key]={'nonadjacentSelfPairs':selfhits}
    for part in ['part_00153','part_00154','part_00156','part_01414']:
        v,f=refs[part];t=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
        overlaps=obj.overlap(t)
        samples=[t.find_nearest(q)[3] for q in points[points[:,1]<-268]]
        samples+=[obj.find_nearest(q)[3] for q in v]
        out[key][part]=dict(trianglePairs=len(overlaps),vertexSurfaceDistanceCm=round(min(samples),4))
print(out)
(p/'bunk-check.json').write_text(json.dumps(out,indent=2))


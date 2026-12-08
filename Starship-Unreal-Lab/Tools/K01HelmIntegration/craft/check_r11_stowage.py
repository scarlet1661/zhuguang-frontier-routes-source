"""Measure the fitted strap, wallet, headset and nearby original R10 handhold."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from r11_stowage import build

group=build()
bpy.context.view_layer.update()
graph=bpy.context.evaluated_depsgraph_get()

def tree(name):
    return BVHTree.FromObject(bpy.data.objects[name], graph)

def along_y(name,x,z,y,sgn):
    ob=bpy.data.objects[name].evaluated_get(graph)
    inv=ob.matrix_world.inverted()
    hit,p,_,_=ob.ray_cast(inv@Vector((x,y,z)),inv.to_3x3()@Vector((0,sgn,0)))
    if not hit:
        raise ValueError((name,x,z))
    return (ob.matrix_world@p).y

pad_depths={}
for tag,name,cx in (("aft","Crew headset | moulded ear housing",534.1),
                    ("forward","Crew headset | moulded ear housing.001",561.95)):
    pad="Headset dock | "+tag+" moulded elastomer buffer"
    values=[]
    for dx in (-.32,-.16,.16,.32):
        for dz in (-.32,0,.32):
            x,z=cx+dx,143.3+dz
            pad_y=along_y(pad,x,z,-192,-1)
            cup_y=along_y(name,x,z,-225,1)
            values.append(pad_y-cup_y)
    assert min(values)>0 and max(values)<.09,values
    pad_depths[tag]=[round(min(values),4),round(max(values),4)]

pocket="Chart wallet | scalloped front pocket"
bottom="Wallet | continuous folded canvas bottom and captured welt"
bottom_tree=tree(bottom)
bottom_hits=[]
for x in range(505,568):
    face=along_y(pocket,x,136.12,195,1)
    for t in (.15,.48,.85):
        y=face+(221.25-face)*t
        q,_,_,_=bottom_tree.ray_cast(Vector((x,y,138)),Vector((0,0,-1)),4)
        if q is None:
            raise ValueError(f"Gap under the retained fabric at x={x}, y={y}")
        bottom_hits.append(q.z)

def bvh_world(ob):
    obj=ob.evaluated_get(graph)
    data=obj.to_mesh()
    try:
        verts=[obj.matrix_world@v.co for v in data.vertices]
        polys=[tuple(p.vertices) for p in data.polygons]
        return BVHTree.FromPolygons(verts,polys),verts
    finally:
        obj.to_mesh_clear()

grip_tree,grip_verts=bvh_world(bpy.data.objects["Entry | elbowed grab, ferrules and padded continuous hand area"])
overlaps={}
near=float("inf")
hand_gap=float("inf")
verts=[]
fitting_x=[]
for ob in group.objects:
    grid,points=bvh_world(ob)
    verts.extend(points)
    if not ob.name.startswith("Starboard | inner liner"):
        fitting_x.extend(p.x for p in points)
    collisions=grid.overlap(grip_tree)
    if collisions:
        overlaps[ob.name]=len(collisions)
    if ob.name.startswith("Wallet |"):
        near=min(near,min(grip_tree.find_nearest(p)[3] for p in points),
                 min(grid.find_nearest(p)[3] for p in grip_verts))
        hand_gap=min(hand_gap,min(grid.find_nearest(p)[3] for p in grip_verts if 149<p.z<178))
assert not overlaps and near>0 and hand_gap>=6.22,(near,hand_gap,overlaps)
source=Path(bpy.data.filepath)
sweep=json.loads((source.parent/"door-glass-clearance.json").read_bytes())
door_end=max(d["continuousSweptBoundsCm"][1][0] for d in sweep["doors"].values())
clearance=min(p.x for p in verts)-door_end
fitting_gap=min(fitting_x)-door_end
old_web=bpy.data.objects["Sidewall | pierced continuous inner web"]
old_web_gap=min((old_web.matrix_world@v.co).x for v in old_web.data.vertices)-door_end
assert fitting_gap>30 and abs(clearance-old_web_gap)<.001 and clearance>0,(fitting_gap,clearance,old_web_gap)
# A double-sided CPU ray alone would have passed the broken original web.
# Validate the first-facing normal and the opening separately on its finite mesh.
wall=bpy.data.objects["Starboard | inner liner and returns to the retained outer facing"]
wall_grid,_=bvh_world(wall)
hits=0
for x in (465.,500.,534.1,548.,561.95,610.,640.,660.,681.,697.,711.):
    for z in (130.,139.,147.,156.,162.,167.,174.,183.):
        p,normal,_,_=wall_grid.ray_cast(Vector((x,-190,z)),Vector((0,-1,0)),60)
        if 652<x<704 and 146<z<168:
            assert p is None, (x,z,p)
        else:
            assert p is not None and normal.y>.999 and abs(p.y+221.09)<.002,(x,z,p,normal)
            hits+=1
receipt=dict(source=str(source),collection=group.name,objects=[o.name for o in group.objects],
             doorSweepXGapCm=round(clearance,3),stowedFittingsToDoorSweepXGapCm=round(fitting_gap,3),
             unchangedWebDoorSweepXGapCm=round(old_web_gap,3),handholdIntersections=overlaps,
             nearestSampledGrabToNewWalletCm=round(near,3),centralHandAreaToAdditionsCm=round(hand_gap,3),
             testedWalletBottomRays=len(bottom_hits),
             tracedBottomZCm=[round(min(bottom_hits),3),round(max(bottom_hits),3)],
             earPadDesignCompressionCm=pad_depths,linerInwardFirstHits=hits,uncoveredServiceApertureCm=[52,22],
             linerGaugeCm=0.16)
out=Path(sys.argv[sys.argv.index("--")+1]);out.parent.mkdir(exist_ok=True,parents=True)
out.write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf8")
print(receipt)


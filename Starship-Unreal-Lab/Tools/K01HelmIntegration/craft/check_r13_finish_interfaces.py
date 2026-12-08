"""Verify R13 join details using actual retained meshes and hull coordinates."""
from pathlib import Path
import json
import math
import sys
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from r13_finish_interfaces import build, GROUP, RETIRED
group=bpy.data.collections.get(GROUP) or build()
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def ray(obj,start,direction):
    m=obj.matrix_world
    inv=m.inverted()
    ok,p,_,_=obj.ray_cast(inv@Vector(start),inv.to_3x3()@Vector(direction))
    return m@p if ok else None

def world_tree(ob):
    ev=ob.evaluated_get(dg)
    mesh=ev.to_mesh()
    pts=[ev.matrix_world@v.co for v in mesh.vertices]
    faces=[tuple(p.vertices) for p in mesh.polygons]
    t=BVHTree.FromPolygons(pts,faces)
    ev.to_mesh_clear()
    return t

edges={}
for ob in group.objects:
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bad=sum(not e.is_manifold for e in bm.edges)
    no_area=sum(f.calc_area()<.00000006 for f in bm.faces)
    bm.free()
    if bad or no_area:edges[ob.name]=[bad,no_area]
if edges:raise ValueError(("Open or degenerate finish part",edges))

def obj(n):return bpy.data.objects[n]
bar="Seat riser | transverse hat section.001"
inter=[]
for name in RETIRED[:4]:
    cuts=world_tree(obj(bar)).overlap(world_tree(obj(name)))
    inter.append([name,len(cuts)])
assert sum(v for _,v in inter)>0,inter
cap=obj("Seat retrofit | four-bore deck closure")
seal=obj("Seat retrofit | compressed perimeter bead")
floor_top=1.65
cs=[(725+17*math.cos(math.pi*(.25+i*.5)),17*math.sin(math.pi*(.25+i*.5))) for i in range(4)]
screws=[]
for i,(x,y) in enumerate(cs):
    ob=obj(f"Seat retrofit | flush recessed fixing {i+1}")
    def z(o,dy):
        v=ray(o,(x,y+dy,4),(0,0,-1))
        return None if v is None else round(v.z,4)
    row=(z(cap,0),z(ob,0),z(ob,.32),z(cap,.85))
    assert row[0] is None and row[1]<row[2]<row[3] and row[3]-row[2]<.04,row
    screws.append(row)
min_clear=29.7-max(v.co.z for v in cap.data.vertices)
assert min_clear>27
# Verify both long lenses are unobstructed in the actual width and their
# one-piece surround reaches the original pressure lining all the way around.
apertures=0
side_check={}
for side,tag in ((-1,"Starboard"),(1,"Port")):
    lamp=obj(tag+" light | one-piece radiused lens surround")
    for x in (510.03,511.,520.,560.,586.,605.,668.5,698.,699.97):
        for v in (-2.45,0,2.45):
            if ray(lamp,(x,side*125+v,235),(0,0,1)) is not None:raise ValueError(("Occluded lamp",x,v))
            apertures+=1
    for x in (512,545,605,655,698):
        a=ray(lamp,(x,side*125+4.1,245),(0,0,-1))
        assert a is not None and a.z>242.5
    for j,(sx,suffix) in enumerate(((586.6,""),(635.5,".001"))):
        if side>0:suffix=(".002",".003")[j]
        old=obj("Fuselage trim | double-lipped expansion joint"+suffix)
        new=obj(tag+f" wall joint {int(sx)} | lower formed receiver")
        host=obj("Hull lining | CockpitWallReturn"+("Right" if side<0 else "Left"))
        peak_fork=0;front_new=0;buried=0;bad=[]
        for zi in range(1180,1296,2):
            z=zi*.1
            for u in (-1.45,-1.15,-.90,0,.90,1.15,1.45):
                start=(sx+u,side*197,z)
                d=(0,side,0)
                ro=ray(old,start,d)
                rh=ray(host,start,d)
                rn=ray(new,start,d)
                if not ro or not rh:continue
                if abs(ro.y)>=abs(rh.y):buried+=1;continue
                peak_fork+=1
                if rn is None or abs(rn.y)>abs(ro.y)-.003:bad.append([sx+u,z])
                else:front_new+=1
        if bad:raise ValueError(("Old fork still breaks through terminal",tag,sx,bad[:12],len(bad)))
        assert peak_fork and buried
        side_check[tag+str(sx)]=dict(oldLipAheadOfWall=peak_fork,received=front_new,buriedInExistingPanel=buried)
report=dict(parts=len(group.objects),oldSeatCrossmemberAndDrumContactFaces=inter,
            oldDrumBottomCm=2.,deckSurfaceCm=floor_top,blankToCrossmemberVerticalClearanceCm=round(min_clear,3),
            actualOpenCounterboresAndRecessHeights=screws,roofUnblockedPositionRays=apertures,
            sideTrim=side_check,retiredDisplayOnly=list(RETIRED),closedSolids=True)
out=folder.parents[2]/'Automation/Evidence/K01HelmIntegration/craft-r13/finish-interfaces.json'
out.write_text(json.dumps(report,indent=2))
print(json.dumps(report))

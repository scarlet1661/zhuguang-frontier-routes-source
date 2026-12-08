"""An opened mess seat at the Kestrel crew desk. All modelling dimensions are ship cm."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo
from galley_berth_pocket_model import emit

OUTPUT = geo.STUDY / "galley-dining-b/meal/model"
DESK = "part_00180"
BAG = ("part_00181", "part_01362", "part_01363", "part_01364")
SHIFT = np.array((118., -6., -8.35))
STRUCTURE, ENAMEL, STEEL, RUBBER = "mat_0233", "mat_0020", "mat_0002", "mat_0000"
FABRIC, SEAM = "mat_0023", "mat_0019"
CERAMIC, TEA = "mat_0130", "mat_0132"
RICE, YOLK, HERBS = "mat_0025", "mat_0116", "mat_0035"
TOP = 86.75


def section(x0, x1, y0, y1, radius, z, n=5):
    return [(x, y, z) for x, y in geo.ring(x0, x1, y0, y1, radius, n)]


def rect_levels(part, extent, levels, mat, radius):
    x0, x1, y0, y1 = extent
    part.loft([section(x0+i, x1-i, y0+i, y1-i, radius-i, z) for z,i in levels], mat, False, True)


def lathe(part, x, y, profile, mat, n=32):
    # Profile follows the underside, outer wall, rolled lip and inner wall.
    loops=[]
    for radius,z in profile:
        loops.append([(x+radius*math.cos(k*math.tau/n), y+radius*math.sin(k*math.tau/n), z)
                      for k in range(n)])
    part.loft(loops, mat, False, True)


def path_tube(part, points, radius, mat, n=12):
    pts=np.array(points, dtype=float)
    start=pts[-1]-pts[0]
    ref=np.eye(3)[np.argmin(np.abs(start))]
    loops=[]
    for i,pt in enumerate(pts):
        tangent=pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]
        tangent/=np.linalg.norm(tangent)
        normal=np.cross(tangent,ref)
        if np.linalg.norm(normal)<.01:
            ref=np.eye(3)[np.argmin(np.abs(tangent))]
            normal=np.cross(tangent,ref)
        normal/=np.linalg.norm(normal)
        side=np.cross(tangent,normal)
        loops.append([pt+radius*(normal*math.cos(k*math.tau/n)+side*math.sin(k*math.tau/n)) for k in range(n)])
    part.loft(loops,mat,False,True)


def ellipse(part,centre,radii,mat,turn=0.,n=16):
    x,y,z=centre
    nx,ny,nz=radii
    loops=[]
    for lat in (-1.52,-1.0,-.55,0.,.55,1.0,1.52):
        loop=[]
        for k in range(n):
            a=k*math.tau/n
            u,v=nx*math.cos(lat)*math.cos(a),ny*math.cos(lat)*math.sin(a)
            loop.append((x+u*math.cos(turn)-v*math.sin(turn),y+u*math.sin(turn)+v*math.cos(turn),z+nz*math.sin(lat)))
        loops.append(loop)
    part.loft(loops,mat,False,True)


def seat():
    p=geo.Part("Seat-pan-and-upholstery")
    limits=(203.,253.,152.2,194.6)
    rect_levels(p,limits,[(45.0,1.4),(45.4,.55),(46.25,.1),(47.0,.1)],STRUCTURE,6.7)
    rect_levels(p,limits,[(46.8,1.2),(47.4,.48),(48.1,.15),(50.9,0),(52.3,.42),
                           (53.0,1.2),(53.6,2.6),(53.8,4.0)],FABRIC,6.65)
    # Narrow bound seam follows the pressing; a recessed stitch starts below
    # the seating face and does not create a second top edge.
    p.loft([section(203.1+i,252.9-i,152.3+i,194.5-i,6.45-i,z)
            for i,z in ((.02,48.48),(-.14,48.64),(-.15,48.84),(.02,49.00))],SEAM)
    return p


def folded_support():
    p=geo.Part("Seat-deck-feet-and-folding-stays")
    for x in (209.4,246.6):
        # Telescoping front legs with deck feet, articulated pintle under the pan.
        y=158.1
        lathe(p,x,y,[(2.32,1.65),(2.45,1.89),(2.23,3.27),(1.8,4.13),(1.66,4.32)],RUBBER,20)
        lathe(p,x,y,[(1.64,3.12),(1.64,8.55),(1.48,9.05),(1.48,40.5),(1.72,41.40),(1.72,44.7)],STRUCTURE,20)
        lathe(p,x,y,[(1.55,7.5),(1.8,7.65),(1.8,8.9),(1.54,9.14)],STEEL,18)
        p.box(x-2,x+2,y-2,y+3.2,42.5,45.4,STRUCTURE)
        # The two folding stays flank the seated knees on the OUTSIDE
        # of the floor legs, leaving a full 44 cm width from front to back.
        x=203.7 if x<228. else 252.3
        # Two bolts into the underside of the structural desk. The diagonal
        # links carry the sitter's load back into this mounting bracket.
        p.box(x-2.25,x+2.25,221.5,244.0,75.72,77.26,STEEL)
        p.box(x-.9,x+.9,224.0,240.5,70.25,75.8,STRUCTURE)
        for yy in (225.5,240.5):
            lathe(p,x,yy,[(1.17,75.05),(1.17,75.77)],STRUCTURE,8)
        for yy,zz in ((229.2,71.6),(238.3,72.3),(191.8,45.2),(185.3,43.1)):
            path_tube(p,[(x-1.8,yy,zz),(x+1.8,yy,zz)],1.65,STEEL)
        # Flat steel links with rounded ends.
        for y0,z0,y1,z1,offset in ((191.8,45.2,229.2,71.6,1.12),(185.3,43.1,238.3,72.3,-1.05)):
            a=math.atan2(z1-z0,y1-y0)
            contour=[]
            for yy,zz,start in ((y0,z0,a+math.pi/2),(y1,z1,a-math.pi/2)):
                for k in range(9):
                    t=start+k*math.pi/8
                    contour.append((yy+1.65*math.cos(t),zz+1.65*math.sin(t)))
            p.loft([[(x+xx,yy,zz) for yy,zz in contour] for xx in (offset-.38,offset+.38)],STRUCTURE,False,True)
        p.box(x-2.05,x+2.05,182.3,194.0,44.0,45.6,STRUCTURE)
    path_tube(p,[(209.4,158.1,19.1),(246.6,158.1,19.1)],1.07,STEEL,16)
    path_tube(p,[(216.3,158.1,19.1),(239.7,158.1,19.1)],1.26,RUBBER,16)
    return p


def tray():
    p=geo.Part("Pressed-serving-tray")
    # Fits alongside the stock clipboard. A return lip surrounds three
    # non-slip inserts, and two reliefs below the raised edge admit fingers.
    levels=[(1.25,TOP+.11),(1.01,TOP+.19),(.17,TOP+1.18),(0.,TOP+1.47),
            (.06,TOP+1.67),(.32,TOP+1.78),(.60,TOP+1.69),(1.58,TOP+.80),(1.83,TOP+.65)]
    p.loft([section(169.7+i,211.0-i,209.8+i,245.5-i,3.5-i,z) for i,z in levels],STRUCTURE,False,True)
    rect_levels(p,(172.,208.8,212.2,243.1),[(TOP+.63,.05),(TOP+.71,.03),(TOP+.76,.10)],RUBBER,.8)
    for x in (174.7,206.2):
        for y in (214.6,240.7):
            lathe(p,x,y,[(.70,TOP+.005),(.86,TOP+.075),(.76,TOP+.22)],RUBBER,12)
    return p


def meal():
    p=geo.Part("Stoneware-bowl-and-breakfast")
    x,y=184.2,227.9
    b=TOP+.75
    lathe(p,x,y,[(3.5,b),(4.2,b+.07),(4.63,b+.38),(4.74,b+.68),
                 (6.25,b+1.02),(8.25,b+1.85),(10.20,b+3.25),(11.32,b+4.53),
                 (11.50,b+5.09),(11.39,b+5.33),(11.10,b+5.40),(10.88,b+5.18),
                 (10.48,b+4.48),(9.77,b+3.78),(8.08,b+2.66),(6.24,b+1.83),(3.55,b+1.42)],CERAMIC,44)
    lathe(p,x,y,[(4.8,b+1.77),(7.65,b+2.36),(9.27,b+3.14),(9.38,b+3.48)],"mat_0116",36)
    ellipse(p,(181.1,228.7,b+4.2),(6.03,5.5,2.7),RICE,.3,20)
    ellipse(p,(184.7,224.1,b+4.30),(3.8,2.9,1.05),RICE,-.27,18)
    ellipse(p,(184.2,224.05,b+5.04),(1.75,1.68,.89),YOLK,0,16)
    # Small cluster of long vegetables and three browned pieces. Visible
    # groupings differ in silhouette without modelling hundreds of grains.
    for xx,yy,t,hh in ((189.0,232.0,-.55,0),(190.0,230.1,-.37,.24),
                          (188.6,227.6,-1.29,.09),(185.4,233.4,-.17,0)):
        path_tube(p,[(xx-2*math.cos(t),yy-2*math.sin(t),b+4.1+hh),
                     (xx,yy,b+4.7+hh),(xx+2*math.cos(t),yy+2*math.sin(t),b+4.29+hh)],.51,HERBS,8)
    for xx,yy,t in ((185.8,231.1,.6),(188.2,224.4,-.45),(190.2,228.1,.33)):
        ellipse(p,(xx,yy,b+4.0),(1.65,1.08,.67),TEA,t,9)
    return p


def cup():
    p=geo.Part("Enamel-mug-with-bent-handle")
    x,y=201.8,237.0
    b=TOP+.76
    lathe(p,x,y,[(2.48,b),(3.0,b+.06),(3.26,b+.31),(3.32,b+.73),
                 (3.64,b+8.0),(3.80,b+8.23),(3.82,b+8.53),(3.66,b+8.76),
                 (3.43,b+8.72),(3.32,b+8.51),(3.27,b+8.12),(2.95,b+1.05)],CERAMIC,32)
    lathe(p,x,y,[(3.19,b+7.10),(3.28,b+7.25)],TEA,32)
    handle=[(x+3.42,y,b+7.27),(x+4.83,y,b+7.66),(x+5.85,y,b+7.52),(x+6.37,y,b+6.8),
            (x+6.51,y,b+5.54),(x+6.22,y,b+4.29),(x+5.41,y,b+3.18),(x+4.43,y,b+2.76),(x+3.28,y,b+2.69)]
    path_tube(p,handle,.44,CERAMIC,12)
    return p


def fork():
    p=geo.Part("Four-tine-table-fork")
    x,y=202.,212.95
    base=TOP+.81
    profile=[(-.65,0),(-.91,.49),(-.94,2.9),(-.51,8.8),(-.41,10.1),
             (-.86,11.65),(-1.16,12.34),(-1.22,13.02),(1.22,13.02),
             (1.16,12.34),(.86,11.65),(.41,10.1),(.51,8.8),(.94,2.9),(.91,.49),(.65,0)]
    p.loft([[(x+xx,y+yy,base+z+.035*yy) for xx,yy in profile] for z in (0,.16)],STEEL,False,True)
    for k in range(4):
        dx=-1.05+.70*k
        contour=[(dx-.15,12.85),(dx-.14,15.38),(dx-.03,16.2),(dx+.04,16.2),(dx+.14,15.38),(dx+.15,12.85)]
        p.loft([[(x+xx,y+yy,base+.035*yy+z) for xx,yy in contour] for z in (0,.12)],STEEL,False,True)
    return p


def imported_stock():
    wanted={DESK,*BAG}
    loaded={}
    for batch in sorted({geo.rows[name]["fbx"] for name in wanted}):
        before=set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(geo.LAB/"SourceData/FBX"/batch),use_custom_normals=True)
        for obj in set(bpy.data.objects)-before:
            if obj.name not in wanted:
                bpy.data.objects.remove(obj,do_unlink=True)
                continue
            row=geo.rows[obj.name]
            assert np.allclose(np.array(obj.matrix_world),np.eye(4),atol=.0001)
            # Stock files store vertices pivot-relative in metres; the edit
            # scene uses centimetres in absolute ship coordinates.
            move=SHIFT if obj.name in BAG else np.zeros(3)
            matrix=Matrix.Translation((np.array(row["origin"])+move)*geo.MIRROR) @ Matrix.Scale(100.,4)
            obj.data.transform(matrix)
            for i,name in enumerate(row["slots"]):
                obj.data.materials[i]=geo.material(name)
            loaded[obj.name]=obj
    assert set(loaded)==wanted
    return loaded


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    stock=imported_stock()
    parts=[emit(f()) for f in (seat,folded_support,tray,meal,cup,fork)]
    uv_names=[u.name for u in stock[DESK].data.uv_layers]
    assert len(uv_names)==2
    groups={}
    for obj in parts:
        for layer,name in zip(obj.data.uv_layers,uv_names,strict=True):
            layer.name=name
        v,t=geo.geometry(obj)
        groups[obj.name]={"boundsShipCm":[v.min(0).round(3).tolist(),v.max(0).round(3).tolist()],"triangles":len(t)}
    knee_min=np.array([206.,204.,53.9])
    knee_max=np.array([250.,241.,75.5])
    box=geo.Part("Check-seated-knees")
    box.box(knee_min[0],knee_max[0],knee_min[1],knee_max[1],knee_min[2],knee_max[2],RUBBER)
    ref=emit(box)
    v,f=geo.geometry(ref)
    box_bvh=BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
    bpy.data.objects.remove(ref,do_unlink=True)
    checked={}
    for obj in [*stock.values(),*parts]:
        v,f=geo.geometry(obj)
        bvh=BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
        hits=len(box_bvh.overlap(bvh))
        inside=int(np.all((v>knee_min)&(v<knee_max),axis=1).sum())
        assert not hits and not inside,(obj.name,hits,inside)
        checked[obj.name]={"crossings":hits,"verticesInside":inside}
    blend=OUTPUT/"K01-crew-desk-meal-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [stock[DESK],*parts]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=stock[DESK]
    bpy.ops.object.join()
    geo.OUT=OUTPUT
    assets=geo.export(list(stock.values()))
    for row in assets.values():
        row["sha256"]=geo.digest(OUTPUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    assert assets[DESK]["triangles"]==224+sum(p["triangles"] for p in groups.values())
    for id in BAG:
        assert assets[id]["triangles"]==assets[id]["sourceTriangles"] and assets[id]["sourceSlots"]==assets[id]["slots"]
    check=dict(tabletopHeightCm=TOP, clipboardNearestTrayEdgeGapCm=2.,
               kneeBoxShipCm=[knee_min.tolist(),knee_max.tolist()],kneeBoxMeshChecks=checked,
               cushionTopToTableUndersideCm=round(77.25-53.8,2),
               mealFrontToOppositeBerthClearCm=round(152.2+182.5,2),
               floorSupportPart="part_00740",floorTopCm=1.65,
               contact0202ShipDeltaCm=SHIFT.tolist(),duffelRestCm=1.65,
               seatContactBoxShipCm=[[205.,154.,46.],[251.,193.,53.]],
               photo={"eye":[145,24,145],"look":[233,249,80],"hFov":68},
               log="Stock paper, pen, terminal and personal-log action are retained.")
    report=dict(design="B shared dining and existing crew desk",blendSha256=geo.digest(blend),assets=assets,
                components=groups,assemblyFit=check,installed=False,editableCoordinates="Blender x,-y,z in ship cm")
    (OUTPUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps({i:r["triangles"] for i,r in assets.items()}))


if __name__=="__main__":
    main()

"""One level Kestrel mess worktop. Only its concealed back edge fits around the wall cabinet."""
from pathlib import Path
import json
import math
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meal_step_model as previous
from meal_step_model import geo, IDS, PIVOT, DOOR_ANGLE, PAINT, RIM, SHADOW, LINER, ALLOY, slab_xy

OUT=previous.ROOT/"flush-cabinet/model"
TOP,BOTTOM,FRONT=86.75,83.95,200.
FIXED=[]


def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def rear(x):
    # The two fixed wall parts have different front faces: y=293 and y=288.25.
    return 308.-15.65*smooth((x-267.)/12.)-4.65*smooth((x-279.)/6.)


def station(x):
    radius=3.2
    dx=max(radius-(x-165.),radius-(391.5-x),0.)
    inset=radius-math.sqrt(max(0.,radius*radius-dx*dx))
    return [x,FRONT+inset,rear(x)-inset,TOP]


def tabletop():
    p=geo.Part(IDS[0])
    xs=sorted({165.,165.16,165.64,166.43,167.26,168.2,172.,202.,252.,262.,
               *np.linspace(267.,279.,13).tolist(),*np.linspace(279.,285.,7).tolist(),
               295.,305.,315.,325.,350.,381.,388.3,389.25,390.32,391.,391.34,391.5})
    stations=[station(x) for x in xs]
    loops=[]
    for x,f,b,z in stations:
        # Same section from end to end, including in front of the wall cut-out.
        yz=[(f+.98,z),(f+.53,z-.08),(f+.17,z-.26),(f,z-.55),
            (f,z-1.30),(f+.06,z-1.49),(f+.12,z-2.1),(f+.30,z-2.54),(f+.70,BOTTOM),
            (b-.70,BOTTOM),(b-.30,z-2.54),(b-.12,z-2.10),(b-.06,z-1.49),
            (b,z-1.30),(b,z-.55),(b-.17,z-.26),(b-.53,z-.08),(b-.98,z)]
        loops.append(p.loop([(x,y,h) for y,h in yz]))
    mats=[PAINT,PAINT,PAINT,RIM,RIM,RIM,RIM,RIM,"mat_0020",RIM,RIM,RIM,RIM,RIM,PAINT,PAINT,PAINT,PAINT]
    for a,b in zip(loops,loops[1:]):
        for i,m in enumerate(mats):
            j=(i+1)%len(a)
            p.face([a[i],a[j],b[j],b[i]],m)
    p.face(loops[0][::-1],PAINT)
    p.face(loops[-1],PAINT)
    for x in (203.7,252.3):
        slab_xy(p,(x-3.,x+3.,220.5,246.),77.21,BOTTOM+.04,RIM,.60)
    return p,stations


def record_box(p,name,b,mat,r=.35):
    x0,x1,y0,y1,z0,z1=b
    slab_xy(p,(x0,x1,y0,y1),z0,z1,mat,min(r,(x1-x0)*.35))
    FIXED.append(dict(name=name,min=[x0,y0,z0],max=[x1,y1,z1]))


def carcass():
    p=geo.Part(IDS[1])
    for name,b,mat in [
        ("leftSide",(315.5,318.1,208.9,287.52,5.3,BOTTOM),PAINT),
        ("hingeSide",(388.7,390.5,208.9,287.52,5.3,BOTTOM),PAINT),
        ("innerBack",(318.1,388.7,285.2,287.52,6.8,BOTTOM),"mat_0019")]:
        record_box(p,name,b,mat)
    return p


def leaf():
    p=previous.cabinet_door()
    # The only middle vertices form the finger cup. Its original pocket depth,
    # shape and depth clearance all stay intact as the free end rises.
    bottom=8.5
    p.v=[(x,y,z+16.75 if z>bottom+2. else z) for x,y,z in p.v]
    return p


def shelves():
    p=geo.Part(IDS[3])
    for i,z in enumerate((30.8,54.0)):
        record_box(p,"shelf"+str(i+1),(318.15,388.61,214.5,285.12,z-1.18,z),LINER)
        for x in (318.2,387.83):
            slab_xy(p,(x,x+.68,219.5,282.),z-2.55,z-1.18,RIM,.24)
        for x in (321.,383.):
            slab_xy(p,(x,x+1.6,284.34,284.83),z+.01,z+.17,"mat_0012",.18)
    return p


def frame():
    p=geo.Part(IDS[4])
    for name,b,mat in [
        ("setbackPlinth",(317.45,388.6,213.1,285.70,1.65,6.02),SHADOW),
        ("cupboardFloor",(315.8,390.25,208.82,287.42,5.91,7.86),LINER),
        ("upperJamb",(318.05,388.75,208.86,215.1,80.38,BOTTOM),PAINT),
        ("leftJamb",(318.06,318.60,208.86,214.1,7.86,80.39),RIM),
        ("rightJamb",(388.22,388.76,208.86,214.1,7.86,80.39),RIM)]:
        record_box(p,name,b,mat,.32)
    for z in (16.,72.75):
        slab_xy(p,(388.22,388.67,210.12,213.47),z-.84,z+.84,ALLOY,.13)
    return p


def tree(vf):
    v,f=vf
    return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)


def flat_proof(obj,vf):
    bvh=tree(vf)
    samples=[]
    for x in (171.,190.,228.,268.,280.,286.,300.,315.,330.,351.,374.,386.):
        f=bvh.ray_cast((x,178.,85.80),(0,1,0))[0]
        for y in (202.,245.,278.):
            a=bvh.ray_cast((x,y,110.),(0,0,-1))[0]
            b=bvh.ray_cast((x,y,80.),(0,0,1))[0]
            assert a and b and f
            samples.append([x,y,round(a.z,5),round(b.z,5),round(f.y,5)])
    values=np.array(samples)
    assert np.max(abs(values[:,2]-TOP))<.001 and np.max(abs(values[:,3]-BOTTOM))<.001
    assert np.max(abs(values[:,4]-FRONT))<.001
    mesh=obj.data
    uv=mesh.uv_layers[0].data
    max_uv_error=0.
    top_faces=[]
    for poly in mesh.polygons:
        if max(abs(mesh.vertices[i].co.z-TOP) for i in poly.vertices)>.001:continue
        top_faces.append(poly.index)
        assert mesh.materials[poly.material_index].name==PAINT
        for j in poly.loop_indices:
            v=mesh.vertices[mesh.loops[j].vertex_index].co
            max_uv_error=max(max_uv_error,abs(uv[j].uv.x-v.x/100.),abs(uv[j].uv.y-v.y/100.))
    assert top_faces and max_uv_error<.000001
    top_verts=set(i for j in top_faces for i in mesh.polygons[j].vertices)
    return dict(units="ship cm",samplesXYZBottomFrontY=samples,
                sampledTopZDifferenceCm=round(float(np.ptp(values[:,2])),6),
                sampledFrontYDifferenceCm=round(float(np.ptp(values[:,4])),6),
                sampledEdgeThicknessRangeCm=[round(float(v),4) for v in
                                            (np.min(values[:,2]-values[:,3]),np.max(values[:,2]-values[:,3]))],
                topVertices=len(top_verts),topVertexZDifferenceCm=max(mesh.vertices[i].co.z for i in top_verts)
                            -min(mesh.vertices[i].co.z for i in top_verts),topFaces=len(top_faces),
                topSingleMaterial=PAINT,maxContinuousPlanarUVError=max_uv_error,
                backEdge="Shaped only behind the right hand worktop to clear fixed wall parts part_00195 and part_00196")


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=previous.ROOT/"meal/model/K01-crew-desk-meal-B.blend"
    assert geo.digest(source)==json.loads((source.parent/"geometry.json").read_bytes())["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    old={k:bpy.data.objects[k] for k in IDS}
    uv_names=[v.name for v in old[IDS[0]].data.uv_layers]
    kept=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name not in IDS]
    assert len(kept)==6
    for o in old.values():bpy.data.objects.remove(o,do_unlink=True)
    upper,stations=tabletop()
    new=[p.object() for p in (upper,carcass(),leaf(),shelves(),frame())]
    for o in new:
        for uv,name in zip(o.data.uv_layers,uv_names,strict=True):uv.name=name
    (OUT/"fixed-contact.json").write_text(json.dumps(dict(tableStations=stations,tableThickness=2.8,
                                              cabinetBoxes=FIXED),indent=2),encoding="utf8")
    meshes={o.name:geo.geometry(o) for o in new+kept}
    flat=flat_proof(new[0],meshes[IDS[0]])
    trees={k:tree(vf) for k,vf in meshes.items() if k!=IDS[2]}
    # Recheck the actual two wall front meshes, not just the rear-edge bounding rectangles.
    from berth_fold_clearance import raw_fbx
    sys.path.insert(0,str(next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py")).parent))
    keys=("part_00195","part_00196")
    wall=dict(raw_fbx(geo.LAB/"SourceData/FBX/batch_001.fbx",{k:geo.rows[k] for k in keys}))
    wallhits={k:{j:len(tree(wall[k]).overlap(trees[j])) for j in IDS if j!=IDS[2]} for k in keys}
    assert all(v==0 for row in wallhits.values() for v in row.values()),wallhits
    p,f=meshes[IDS[2]]
    extras={k:tree(v) for k,v in wall.items()}
    poses=[]
    for deg in range(85):
        s,c=math.sin(math.radians(deg)),math.cos(math.radians(deg))
        x,y,z=(p-PIVOT).T
        pose=np.stack((c*x-s*y,s*x+c*y,z),axis=1)+PIVOT
        leaf_tree=tree((pose,f))
        for k,t in (trees|extras).items():
            assert not leaf_tree.overlap(t),(deg,k)
        if deg in (0,42,84):poses.append(dict(degrees=deg,boundsShipCm=[pose.min(0).tolist(),pose.max(0).tolist()]))
    editable=OUT/"K01-Mess-Flush-Cabinet-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    bpy.ops.object.select_all(action="DESELECT")
    for o in (new[0],*kept):o.select_set(True)
    bpy.context.view_layer.objects.active=new[0];bpy.ops.object.join()
    geo.OUT=OUT
    meta=geo.export(new)
    for r in meta.values():r["sha256"]=geo.digest(OUT/"fbx"/(Path(r["asset"]).name+".fbx"))
    report=dict(design="Flush continuous dining worktop and full-height fixed cupboard B",
                baseBlendSha256=geo.digest(source),blendSha256=geo.digest(editable),assets=meta,
                flatSurfaceInspection=flat,existingWallCabinetCrossings=wallhits,
                hingesShipCm={IDS[2]:[PIVOT.tolist(),[0,0,1],DOOR_ANGLE]},
                sweep=dict(samples=85,triangleCrossings=0,checked=list(trees|extras),poseBounds=poses),
                carriedFromMealB=[k for k in meshes if k not in IDS],desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("EXPORTED",[(k,v["triangles"]) for k,v in meta.items()],flush=True)


if __name__=="__main__":
    main()

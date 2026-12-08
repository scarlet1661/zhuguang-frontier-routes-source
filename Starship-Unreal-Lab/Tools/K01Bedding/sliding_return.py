"""Cut a second, flush pull into the trailing edge of the E bunk's rear sliding leaf."""
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sliding_fronts as bed

BASE=bed.OUT
OUT=BASE.with_name("sliding-e-return")
CX,Z,FACE=323.63,34.75,-186.45


def cut_leaf(skin):
    """Keep each perimeter bevel; replace only the two sheet faces with punched faces."""
    bm=bmesh.new()
    bm.from_mesh(skin.data)
    uv_layers=list(bm.loops.layers.uv.values())
    contour=bed.ring(CX-2.17,CX+2.17,Z-5.98,Z+5.98,1.73)
    rings=[]
    def paint(verts):
        face=bm.faces.new(verts)
        face.material_index=skin.data.materials.find(bed.PAINT)
        face.normal_update()
        axis=max(range(3),key=lambda i:abs(face.normal[i]))
        u,v=((1,2),(0,2),(0,1))[axis]
        for loop in face.loops:
            for layer in uv_layers:
                loop[layer].uv=(loop.vert.co[u]/100,loop.vert.co[v]/100)
    for y in (FACE,FACE-.67):
        face,=[p for p in bm.faces if len(p.verts)==len(contour)
               and all(abs(v.co.y+y)<.001 for v in p.verts)]
        corners=list(face.verts)
        xs=[v.co.x for v in corners]
        zs=[v.co.z for v in corners]
        outer_profile=bed.ring(min(xs),max(xs),min(zs),max(zs),.95)
        outer=[min(corners,key=lambda v:(v.co-Vector((x,-y,z))).length_squared) for x,z in outer_profile]
        assert len(set(outer))==len(contour)
        bm.faces.remove(face)
        inner=[bm.verts.new((x,-y,z)) for x,z in contour]
        for i in range(len(inner)):
            j=(i+1)%len(inner)
            paint([outer[i],outer[j],inner[j],inner[i]])
        rings.append(inner)
    for i in range(len(contour)):
        j=(i+1)%len(contour)
        paint([rings[0][i],rings[0][j],rings[1][j],rings[1][i]])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(skin.data)
    bm.free()
    skin.data.update()


def add_return_cup(grip):
    # The opening widens behind the right lip so fingers can pull toward the jamb.
    # The outer shell and the inner well are joined at the rim and capped separately.
    profiles=[
        (.20,3.78,10.90,1.44,-3.08),
        (.17,4.05,11.18,1.49,-2.77),
        (0.,4.13,11.63,1.65,-.63),
        (0.,4.13,11.63,1.65,-.12),
        (0.,4.86,12.52,1.88,-.12),
        (0.,4.97,12.62,1.92,.035),
        (0.,4.81,12.46,1.85,.14),
        (0.,3.58,11.14,1.49,.14),
        (0.,3.40,10.97,1.42,-.05),
        (0.,3.38,10.89,1.40,-.34),
        (.19,3.55,10.69,1.39,-1.16),
        (.20,3.62,10.39,1.34,-2.26),
        (.16,3.02,9.85,1.17,-2.61),
    ]
    profiles=[bed.plane(bed.ring(CX+dx-w/2,CX+dx+w/2,Z-h/2,Z+h/2,r),FACE+offset)
              for dx,w,h,r,offset in profiles]
    piece=bed.Part(bed.RIGHT_GRIP)
    piece.loft(profiles,bed.DARK,closed=False,caps=True,
               materials=[bed.DARK]*4+[bed.SATIN]*5+[bed.DARK]*3)
    shell=piece.object()
    old_slots=[m.name for m in grip.data.materials]
    bpy.ops.object.select_all(action="DESELECT")
    shell.select_set(True)
    grip.select_set(True)
    bpy.context.view_layer.objects.active=grip
    bpy.ops.object.join()
    assert [m.name for m in grip.data.materials]==old_slots


def check_reach(objects):
    """Read the actual punched mesh and trace normal finger approaches inside the cup."""
    results=[]
    for travel in (0.,49.,98.):
        trees={}
        for obj in objects:
            pos,tris=bed.geometry(obj)
            if obj.name in (bed.RIGHT,bed.RIGHT_GRIP):
                pos[:,0]-=travel
            trees[obj.name]=BVHTree.FromPolygons(pos.tolist(),tris,all_triangles=True)
        depths=[]
        for dx in (-.85,0.,.85):
            for dz in (-3.4,0.,3.4):
                origin=Vector((CX+dx-travel,-155.,Z+dz))
                found=[]
                for name,tree in trees.items():
                    point,_,_,distance=tree.ray_cast(origin,(0.,-1.,0.),50.)
                    if point is not None:
                        found.append((distance,name,point.y))
                _,name,front_hit=min(found)
                assert name==bed.RIGHT_GRIP and FACE-front_hit>=2.5,(travel,dx,dz,found)
                depths.append(FACE-front_hit)
        results.append(dict(slideCm=travel,approaches=len(depths),minWellDepthCm=round(min(depths),3)))
    leftmax=max(bed.geometry(obj)[0][:,0].max() for obj in objects if obj.name in (bed.LEFT,bed.LEFT_GRIP))
    rearmax=bed.geometry(bpy.data.objects[bed.RIGHT])[0][:,0].max()
    assert CX-1.70-bed.TRAVEL-leftmax>2.5
    return dict(exposedRearEdgeCm=round(float(rearmax-bed.TRAVEL-leftmax),3),
                mouthToFrontLeafCm=round(float(CX-1.70-bed.TRAVEL-leftmax),3),
                mouthCm=[3.4,10.97],faceProjectionCm=.14,approach=results)


def main():
    reference=json.loads((BASE/"geometry.json").read_bytes())
    source=BASE/"K01-Bunk-Bypass-E.blend"
    assert bed.digest(source)==reference["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    objects=bpy.data.objects
    left=[objects[bed.LEFT],objects[bed.LEFT_GRIP]]
    right=[objects[bed.RIGHT],objects[bed.RIGHT_GRIP]]
    fixed=[objects[k] for k in (bed.DECK,bed.LINER,bed.TRACK)]
    orig_bounds=bed.geometry(right[0])[0]
    cut_leaf(right[0])
    add_return_cup(right[1])
    new_bounds=bed.geometry(right[0])[0]
    assert np.allclose(orig_bounds.min(0),new_bounds.min(0),atol=.0001)
    assert np.allclose(orig_bounds.max(0),new_bounds.max(0),atol=.0001)
    reach=check_reach(left+right+fixed)
    sweep=bed.sweep(left,right,fixed)
    OUT.mkdir(parents=True,exist_ok=True)
    scene=OUT/"K01-Bunk-E-Return.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    bed.OUT=OUT
    assets=bed.export(right)
    for name,part in assets.items():
        prior=reference["assets"][name]
        assert part["slots"]==prior["slots"] and part["pivot"]==prior["pivot"]
        for key in ("sourceTriangles","sourceSlots"):
            part[key]=prior[key]
    receipt=dict(design="E-return",sourceBlendSha256=bed.digest(source),blendSha256=bed.digest(scene),
                 assets=assets,sweep=sweep,returnPull=reach,desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf8")
    print("return pull",reach,sweep,[(n,a["triangles"]) for n,a in assets.items()],flush=True)


if __name__=="__main__":
    main()

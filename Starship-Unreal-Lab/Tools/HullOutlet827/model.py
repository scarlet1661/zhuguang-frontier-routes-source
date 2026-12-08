"""Build the two three-piece, scarf-lapped outlet cowls on their original pivots."""
from collections import Counter
from hashlib import sha256
import json
from math import cos, floor, radians, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01HullOutlet827/model"
ART = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
sys.path.insert(0, str(ART / "candidate-port-section-p0/source"))
import k1_fbx as fbx

TAGS = ("part_02475", "part_02476")
JOINTS = (-32., 45.)
WIDTH = 30.
OVERLAP = 2.1
REFLECT = np.array([1., -1., 1.])
ROWS = {r["id"]: r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
PIVOTS = {tag: np.array(ROWS[tag]["origin"]) for tag in TAGS}
SEGMENTS = (("Inboard-shoe", -114.70, JOINTS[0]+OVERLAP),
            ("Crown-plate", *JOINTS),
            ("Outboard-shoe", JOINTS[1]-OVERLAP, 114.70))


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3.-2.*t)


def chord_factor(angle):
    """Distance to the actual 48-chord source profile, including intermediate rays."""
    step = 230./48
    delta = (angle+115.) % step - step/2
    return cos(radians(step/2))/cos(radians(delta))


def section(index,t):
    end_return = ease((abs(t)-101.) / 13.7)
    if index==1:
        d = min(t-JOINTS[0], JOINTS[1]-t)
        # Leave real radial space for the two wings beneath the crown lip.
        r0 = 159.02 + 7.25*(1.-ease((d-2.70)/2.40))
        r1 = 171.76-.58*(1.-ease(d/.75))
        aft, fore = -1131.81, -1102.18
    else:
        d = JOINTS[0]-t if index==0 else t-JOINTS[1]
        raised = ease((d-.50)/5.15)
        r0, r1 = 159.02, 164.51+6.59*raised-3.04*end_return
        # Fold the two free lower plate ends toward the housing at the existing cut.
        aft, fore = -1131.02+2.65*end_return, -1102.55-1.24*end_return
    return [(aft+.74,r0), (fore-.83,r0), (fore,r0+.82),
            (fore,r1-1.69), (fore-.44,r1-.77), (fore-1.32,r1-.13),
            (fore-2.20,r1), (aft+2.32,r1-.20), (aft+1.32,r1-.38),
            (aft+.47,r1-.99), (aft,r1-1.83), (aft,r0+.79)]


def position(index,t,x,r,side):
    # Opposed cuts tilt through the plate width. They taper back to the standard
    # radial sections on either side; the two wing tongues use the identical cuts.
    skew = 0.
    for seam,lean in zip(JOINTS,(-7.7,7.9)):
        skew += lean*(x+1117.)/WIDTH * (1.-ease((abs(t-seam)-6.)/17.))
    angle = t+skew
    physical_r = r*chord_factor(angle)
    return (x,side*(470.+physical_r*sin(radians(angle))),78.+physical_r*cos(radians(angle)))


def scalars(index,start,stop):
    lattice = list(np.arange(-115,116,2.25))
    # Match each source silhouette vertex where present.
    lattice += np.linspace(-115,115,49).tolist()
    lattice += [start+.34,stop-.34,-110.,-103.,103.,110.]
    for seam in JOINTS:
        for d in (.0,.46,.92,2.1,2.70,3.75,5.10,5.75,6.65):
            lattice.extend((seam+d,seam-d))
    times=[start,stop]
    for value in lattice:
        if start<value<stop and all(abs(value-i)>.13 for i in times):
            times.append(value)
    return sorted(times)


def mesh_for(tag):
    side=-1 if tag==TAGS[0] else 1
    pts,faces,groups=[],[],[]
    for index,(name,start,stop) in enumerate(SEGMENTS):
        begin=len(pts)
        rings=[]
        for t in scalars(index,start,stop):
            ring=[]
            for x,r in section(index,t):
                ring.append(len(pts))
                pts.append(position(index,t,x,r,side))
            rings.append(ring)
        for a,b in zip(rings,rings[1:]):
            for k in range(len(a)):
                q=(k+1)%len(a)
                faces.append((a[k],a[q],b[q],b[k]))
        faces.extend([rings[0][::-1],rings[-1]])
        groups.append((name,begin,len(pts)))
    pivot=PIVOTS[tag]
    local=(np.asarray(pts)-pivot)*REFLECT*.01
    me=bpy.data.meshes.new(tag)
    me.from_pydata(local.tolist(),[],faces)
    me.update()
    bm=bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold for e in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    ob=bpy.data.objects.new(tag,me)
    bpy.context.collection.objects.link(ob)
    for name,start,stop in groups:
        ob.vertex_groups.new(name=name).add(list(range(start,stop)),1.,"REPLACE")
    me.materials.append(bpy.data.materials.get("mat_0240") or bpy.data.materials.new("mat_0240"))
    primary=me.uv_layers.new(name="UVMap")
    projected=me.uv_layers.new(name="SourceProjection")
    for face in me.polygons:
        face.use_smooth=len(face.vertices)==4
        xyz=local[list(face.vertices)]
        # The original grey surface uses box projection. The return and cut
        # faces also receive non-degenerate coordinates of their own.
        axis=int(np.argmax(np.abs(face.normal)))
        uv=xyz[:,[(axis+1)%3,(axis+2)%3]]
        for k,li in enumerate(face.loop_indices):
            primary.data[li].uv=tuple(uv[k])
            projected.data[li].uv=tuple(uv[k]*.01)
    me.uv_layers.active_index=0
    me.set_sharp_from_angle(angle=radians(37))
    me.calc_loop_triangles()
    indices=np.array([list(t.vertices) for t in me.loop_triangles],int)
    return ob,np.asarray(pts),indices,groups


def bvh(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)


def validate(tag,coords,faces,groups,source):
    side=-1 if tag==TAGS[0] else 1
    # A full triangle can sag between its vertices on the cylindrical underside.
    # Evaluate vertices and edge/face interiors against the old faceted annulus.
    cloud=coords[faces]
    points=np.concatenate([coords,cloud.mean(1),*((cloud[:,i]+cloud[:,(i+1)%3])*.5 for i in range(3))])
    x,y,z=points.T
    angle=np.rad2deg(np.arctan2(side*y-470.,z-78.))
    radii=np.hypot(side*y-470.,z-78.)
    factors=np.array([chord_factor(v) for v in angle])
    assert angle.min()>=-115 and angle.max()<=115 and x.min()>=-1132. and x.max()<=-1102.
    # Source bevels reduce the allowable radial extent at the last 0.6 cm.
    bevel=np.maximum(0.,np.maximum(-1131.4-x,x+1102.6))
    inner=radii-(158.+bevel)*factors
    outer=(172.-bevel)*factors-radii
    assert min(inner.min(),outer.min())>=-.012,(inner.min(),outer.min())
    trees=[]
    for name,start,stop in groups:
        segment=faces[(faces.min(1)>=start)&(faces.max(1)<stop)]
        trees.append(bvh(coords[start:stop],segment-start))
    clashes=[len(trees[i].overlap(trees[j])) for i,j in ((0,1),(1,2),(0,2))]
    assert clashes==[0,0,0],clashes
    current=bvh(coords,faces)
    raw_v,raw_f=source[tag]
    baseline=bvh(raw_v,raw_f)
    # Both adjacent shells and the nozzle stay in the original ship assembly.
    obstacles=(2478,2509,2511,2515,2484) if side==-1 else (2479,2510,2512,2516,2484)
    contact={}
    for id_ in obstacles:
        other="part_%05d"%id_
        adjacent=bvh(*source[other])
        before=len(baseline.overlap(adjacent));now=len(current.overlap(adjacent))
        contact[other]={"sourceIntersectingTrianglePairs":before,"candidateIntersectingTrianglePairs":now}
        assert not (before==0 and now>0),(other,before,now)
    return dict(checkPoints=len(points),innerClearanceCm=round(float(inner.min()),3),
                withinOuterProfileCm=round(float(outer.min()),3),selfIntersections=clashes,
                endAnglesDeg=np.round([angle.min(),angle.max()],3).tolist(),
                adjacentChecks=contact,lapAngleDeg=OVERLAP,lapArcLengthCm=round(radians(OVERLAP)*165.,2))


def load_reference():
    keys={tag for tag in TAGS}
    for number in (2478,2479,2484,2509,2510,2511,2512,2515,2516):
        keys.add("part_%05d"%number)
    meshes=fbx.batch_models(LAB/"SourceData/FBX/batch_013.fbx",keys)
    for tag,folder in {"part_02478":"candidate-port-section-p0","part_02479":"candidate-starboard-section-p0",
                       "part_02484":"candidate-stern-surface-p4","part_02511":"candidate-drive-material-p3",
                       "part_02512":"candidate-drive-material-p3"}.items():
        meshes[tag]=fbx.batch_models(ART/folder/"fbx"/(tag+".fbx"))[tag]
    return {tag:(m["V"]*REFLECT*100+ROWS[tag]["origin"],m["corners"][fbx.triangles(m)]) for tag,m in meshes.items()}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    (OUT/"fbx").mkdir(exist_ok=True,parents=True)
    source=load_reference()
    parts={}
    for tag in TAGS:
        ob,v,f,groups=mesh_for(tag)
        check=validate(tag,v,f,groups,source)
        dest=OUT/"fbx"/("batch_013_"+tag+".fbx")
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={"MESH"},
              axis_forward="-Y",axis_up="Z",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
              use_mesh_modifiers=False,mesh_smooth_type="OFF",use_tspace=True,use_triangles=True,bake_anim=False)
        ob.location=PIVOTS[tag]*REFLECT*.01
        bounds=np.round(np.array([v.min(0),v.max(0)])-PIVOTS[tag],4).tolist()
        parts[tag]=dict(asset="/Game/Wayfarer/Meshes/"+dest.stem,fbx="fbx/"+dest.name,triangles=len(f),
               sourceTriangles=796,slots=["mat_0240"],bindings={"mat_0240":"/Game/Wayfarer/Materials/Instances/MI_mat_0240"},
               uvChannels=2,uvLayers=["UVMap","SourceProjection"],boundsLocalCm=bounds,bounds=bounds,
               sectionTrianglesBySlot={"mat_0240":len(f)},sha256=sha256(dest.read_bytes()).hexdigest(),
               pivot=PIVOTS[tag].tolist(),segments=[g[0] for g in groups],check=check)
    editable=OUT/"K01-Both-Outlet-Laps.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    result=dict(assets=parts,parts=parts,editableScene=editable.name,blendSha256=sha256(editable.read_bytes()).hexdigest(),
                source="SourceData/FBX/batch_013.fbx",selected="B-three-overlapping-segments",engineInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print([(key,row["triangles"],row["check"]) for key,row in parts.items()])


if __name__=="__main__":
    main()

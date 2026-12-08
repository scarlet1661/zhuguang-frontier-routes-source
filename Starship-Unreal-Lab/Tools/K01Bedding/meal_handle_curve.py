"""One continuous stamped bowl inside the existing graphite Kestrel dining pull."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from meal_handle_b import DOOR, PIVOT, PLANE, RIM, ROOT, geo, section

BASE = ROOT / "handle-b"
OUT = ROOT / "handle-curve/model"
# Horizontal inset, lower rise, upper rise, depth, corner radius (cm).
# A common derivative at each station gives tangent-continuous transitions.
PROFILE = np.array([
    [-.12,-.12, .12, 0.00, 1.77], [.10,.085,-.17, .32,1.54],
    [ .16, .20,-.26,  .85, 1.48], [.26, .48, .50,1.76,1.38],
    [ .55, .98, .38, 2.65, 1.18], [1.18,1.96,-.20,3.51,1.10],
    [1.95,2.65,-.78, 3.71,  .88]])
DERIV = np.array([
    [.28,.28,-.30,0.,-.28], [.10,.12,-.19,.57,-.10],
    [.07,.17,0.,.65,-.07],  [.21,.33,.08,.86,-.17],
    [.36,.66,-.30,.93,-.25], [.87,1.02,-.64,.49,-.10],
    [.83,.62,-.47,0.,-.19]])
END = len(PROFILE)-1
STEPS = 5


def profile(t):
    i = min(int(t), END-1)
    u = t-i
    return ((2*u**3-3*u*u+1)*PROFILE[i] + (u**3-2*u*u+u)*DERIV[i] +
            (-2*u**3+3*u*u)*PROFILE[i+1] + (u**3-u*u)*DERIV[i+1])


def ring_at(t):
    return np.array(section(*profile(t))) * geo.MIRROR


def normals_at(t):
    # Each straight side meets its two quarter circles on the same tangent.
    ring = ring_at(t)
    ds = ring_at(min(t+.0001,END))-ring_at(max(t-.0001,0))
    count = len(ring)//4
    angles = [(j//count+j%count/(count-1))*math.pi/2 for j in range(len(ring))]
    tangent = np.array([(-math.sin(a),0.,math.cos(a)) for a in angles])
    normals = np.cross(ds,tangent)
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    if t in (0,END):
        normals[:] = (0.,1.,0.)
    return normals


def key(point):
    return tuple(round(float(np.float32(x)),4) for x in point)


def reshape(obj):
    mesh = obj.data
    original_mats = [m.name for m in mesh.materials]
    graphite = original_mats.index(RIM)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    keyed = {key(v.co):v for v in bm.verts}
    mouth = [keyed[key(q)] for q in ring_at(0.)]
    boundary = {bm.edges.get((v,mouth[(j+1)%len(mouth)])) for j,v in enumerate(mouth)}
    assert None not in boundary
    caps = [f for f in bm.faces if len(f.verts)==len(mouth) and
            all(abs(-v.co.y-PLANE-3.71)<.001 for v in f.verts)]
    assert len(caps)==1
    interior, todo = set(),caps[:]
    while todo:
        f = todo.pop()
        if f in interior:
            continue
        interior.add(f)
        for edge in f.edges:
            if edge not in boundary:
                todo.extend(g for g in edge.link_faces if g not in interior)
    assert len(interior)==9*len(mouth)+1, len(interior)
    bmesh.ops.delete(bm,geom=list(interior),context="FACES")
    assert all(e.is_valid and len(e.link_faces)==1 for e in boundary)
    normals = {}
    ring = mouth
    faces = []
    for t in np.linspace(0, END, END*STEPS+1):
        points = ring_at(t)
        if t:
            deeper = [bm.verts.new(q) for q in points]
            for i,vertex in enumerate(ring):
                j = (i+1)%len(ring)
                faces.append(bm.faces.new((vertex,ring[j],deeper[j],deeper[i])))
            ring = deeper
        for vertex,normal in zip(ring,normals_at(t),strict=True):
            normals[key(vertex.co)] = normal
    faces.append(bm.faces.new(ring))
    for f in faces:
        f.material_index = graphite
        f.smooth = True
        for loop in f.loops:
            x,y,z = loop.vert.co
            # Stable continuous UV across all radii, including a smooth ceiling return.
            u = (x-328.35)*(1.-.075*(-y-PLANE))
            v = (z-66.15)*(1.-.075*(-y-PLANE))
            for layer in bm.loops.layers.uv.values():
                loop[layer].uv=((328.35+u)/100.,(66.15+v)/100.)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(edge.is_manifold for edge in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    new_normals = [(0.,0.,0.)]*len(mesh.loops)
    cup_polys = []
    other_polys = []
    for face in mesh.polygons:
        if face.use_smooth:
            cup_polys.append(face.vertices[:])
            for li in face.loop_indices:
                normal = normals[key(mesh.vertices[mesh.loops[li].vertex_index].co)]
                assert face.normal.dot(Vector(normal))>.80, (face.index,normal,face.normal[:])
                new_normals[li] = normal
        else:
            other_polys.append(face.vertices[:])
    mesh.normals_split_custom_set(new_normals)
    mesh.update()
    assert mesh.has_custom_normals
    # Check the pressed surface against the outer cup shell, excluding the intentional join.
    join = {key(q) for q in ring_at(0.)}
    outside = [f for f in other_polys if all(key(mesh.vertices[i].co) not in join for i in f)]
    coords = [v.co[:] for v in mesh.vertices]
    shell = BVHTree.FromPolygons(coords,outside)
    inside = BVHTree.FromPolygons(coords,cup_polys)
    hits = inside.overlap(shell)
    assert not hits, hits[:4]
    return len(cup_polys)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    receipt=json.loads((BASE/"model/geometry.json").read_bytes())
    source=BASE/"model/K01-Mess-Graphite-Pull-B.blend"
    assert geo.digest(source)==receipt["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    obj=bpy.data.objects[DOOR]
    count=reshape(obj)
    assert len(obj.data.uv_layers)==2
    editable=OUT/"K01-Mess-Continuous-Pull.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    geo.OUT=OUT
    assets=geo.export([obj])
    row=assets[DOOR]
    file=OUT/"fbx"/(Path(row["asset"]).name+".fbx")
    row["sha256"]=geo.digest(file)
    old=receipt["assets"][DOOR]
    native=json.loads((BASE/"native-reopen.json").read_bytes())[DOOR]
    row["sourceSlots"]=[m[0] for m in native["materials"]]
    row["sourceTriangles"]=sum(native["lods"][0]["counts"])
    np.testing.assert_allclose(row["bounds"],old["bounds"],atol=.001)
    assert row["slots"]==row["sourceSlots"] and row["pivot"]==old["pivot"]
    # Verify normals have actually survived the export across the cup's material/UV joins.
    prior=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(file),use_custom_normals=True)
    imported,=set(bpy.data.objects)-prior
    mesh=imported.data
    assert mesh.has_custom_normals
    source_norms={key(v.co):[] for v in obj.data.vertices}
    for loop,cn in zip(obj.data.loops,obj.data.corner_normals,strict=True):
        source_norms[key(obj.data.vertices[loop.vertex_index].co)].append(cn.vector.copy())
    tolerance=.00002
    world=imported.matrix_world
    orient=world.to_3x3().inverted().transposed()
    checked=0
    for face in mesh.polygons:
        for li in face.loop_indices:
            vertex=mesh.vertices[mesh.loops[li].vertex_index]
            p=world@vertex.co
            n=(orient@mesh.corner_normals[li].vector).normalized()
            if key(p) not in source_norms:
                matches=[k for k in source_norms if np.max(np.abs(np.array(k)-np.array(key(p))))<.00015]
                assert len(matches)==1,(key(p),matches)
                k=matches[0]
            else:
                k=key(p)
            assert max(n.dot(expected) for expected in source_norms[k])>1.-tolerance,(li,k,n[:])
            checked+=1
    data=dict(design="B graphite rim with continuous drawn inner bowl",assets=assets,
              baseBlendSha256=geo.digest(source),blendSha256=geo.digest(editable),
              smoothBowl=dict(stations=END*STEPS+1,faces=count,fbxNormalsVerified=checked,
                              joins="C1; front graphite crown and back cap have common planar tangents",
                              interferenceWithBacking=0,depthCm=3.71),
              desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(data,indent=2),encoding="utf8")
    print("MODEL READY",file, row, flush=True)


if __name__=="__main__":
    main()

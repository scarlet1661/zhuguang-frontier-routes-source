"""Single-leaf satin flush pull for the isolated Kestrel dining cabinet. Units: ship cm."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from meal_step_model import geo, IDS, PAINT, RIM, SHADOW, ROOT, PIVOT
from meal_step_model_flush import leaf as base_leaf

BASE = ROOT / "flush-cabinet"
OUT = ROOT / "handle-b/model"
DOOR = IDS[2]
PLANE = 208.32
BOTTOM, TOP = 62.95, 69.35
LEFT, RIGHT = 321.5, 335.2


def section(inset, lower, upper, depth, radius):
    return geo.plane(geo.ring(LEFT+inset, RIGHT-inset, BOTTOM+lower, TOP+upper, radius), PLANE+depth)


def connect(part, profiles, materials):
    rings = [part.loop(profile) for profile in profiles]
    for a, b, mat in zip(rings[:-1], rings[1:], materials, strict=True):
        for i in range(len(a)):
            j = (i+1)%len(a)
            part.face([a[i], a[j], b[j], b[i]], mat)
    return rings


def model():
    legacy = base_leaf()
    part = geo.Part(DOOR)
    # Reuse the door's six perimeter profiles, including its original folded edge.
    n = len(geo.ring(LEFT, RIGHT, BOTTOM, TOP, 1.65))
    perimeter = [legacy.v[i*n:(i+1)*n] for i in range(6)]
    # Rear cap and cup are solid sheet. The inner upper lip curls back above the
    # entrance; the inner floor rises towards the blind end to admit fingertips.
    outside = [
        section(.76, 1.10, .42, 3.85, 1.24),
        section(.55, .88, .66, 3.58, 1.32),
        section(.05, .08, .78, 1.92, 1.53),
        section(-.22, -.22, .85, 1.44, 1.79),
    ]
    front = [
        section(-.55, -.55, .55, .00, 2.20),  # seam on the painted door
        section(-.51, -.51, .51, .085, 2.16),
        section(-.46, -.46, .46, .085, 2.11),
        section(-.41, -.41, .41, .00, 2.06),  # graphite crown flush with door
        section(-.12, -.12, .12, .00, 1.77),
        section( .00,  .00, .00, .075, 1.65),
        section( .11,  .11,-.14, .28, 1.54),
        section( .15,  .27,-.24, .63, 1.48),
        section( .18,  .43,-.24, .86, 1.46),
        section( .21,  .58, .12,1.12, 1.42),
        section( .26,  .66, .52,1.56, 1.35),
        section( .50,  .90, .50,2.75, 1.28),
        section( .83, 1.18, .26,3.56, 1.19),
        section(1.01, 1.37, .08,3.71, 1.10),
    ]
    # Material order matches the baseline. The open cups, rear shells, perimeter
    # and door faces join by shared vertices, with no overlapping front plates.
    profiles = [*perimeter, *reversed(outside)]
    rim = connect(part, profiles, [PAINT]*5 + [RIM, RIM, RIM, RIM])
    part.face(rim[-1], RIM)
    cup = connect(part, front, [PAINT, SHADOW, RIM, RIM, RIM, RIM, RIM, RIM, RIM,
                                RIM, SHADOW, SHADOW, SHADOW])
    part.face(cup[-1], SHADOW)
    for i in range(n):
        j=(i+1)%n
        part.face([cup[0][i],cup[0][j],rim[0][j],rim[0][i]],PAINT)
    # Preserve the hidden reverse-side bumper, including its original polygons.
    bumper = [i for i,m in enumerate(legacy.m) if m=="mat_0012"]
    indices = sorted({idx for i in bumper for idx in legacy.f[i]})
    remap = dict(zip(indices,part.loop([legacy.v[i] for i in indices]),strict=True))
    for i in bumper:
        part.face([remap[j] for j in legacy.f[i]],legacy.m[i])
    return part.object()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = BASE/"model/K01-Mess-Flush-Cabinet-B.blend"
    base = json.loads((BASE/"model/geometry.json").read_bytes())
    assert geo.digest(source) == base["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    old=bpy.data.objects[DOOR]
    uvnames=[v.name for v in old.data.uv_layers]
    old_vertices,_=geo.geometry(old)
    bpy.data.objects.remove(old,do_unlink=True)
    obj=model()
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    assert all(e.is_manifold for e in bm.edges)
    bm.free()
    for uv, name in zip(obj.data.uv_layers,uvnames,strict=True):
        uv.name=name
    vertices, faces=geo.geometry(obj)
    np.testing.assert_allclose(vertices.min(0),old_vertices.min(0),atol=.001)
    np.testing.assert_allclose(vertices.max(0),old_vertices.max(0),atol=.001)
    def tree(v,f):
        return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
    fixed={o.name:tree(*geo.geometry(o)) for o in bpy.context.scene.objects if o.type=="MESH" and o!=obj}
    for angle in range(85):
        a=math.radians(angle)
        delta=vertices-PIVOT
        x,y,z=delta.T
        pose=np.column_stack((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),z))+PIVOT
        moving=tree(pose,faces)
        assert not any(moving.overlap(mesh) for mesh in fixed.values()),angle
    editable=OUT/"K01-Mess-Graphite-Pull-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    geo.OUT=OUT
    assets=geo.export([obj])
    row=assets[DOOR]
    native=json.loads((BASE/"native-reopen.json").read_bytes())[DOOR]
    row["sourceSlots"]=[name for name,_ in native["materials"]]
    row["sourceTriangles"]=sum(native["lods"][0]["counts"])
    assert row["slots"]==row["sourceSlots"]
    row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    result=dict(design="Flush graphite dining-cabinet pull B",baseBlendSha256=geo.digest(source),
                blendSha256=geo.digest(editable),assets=assets,desktopInstalled=False,
                grip=dict(clearMouthMm=[137,64],rimWidthMm=4.6,faceProtrusionMm=0,
                          rearCupMaterial=SHADOW,faceMaterial=RIM,upperFingerReturnMm=7.6),
                sweep=dict(samples=85,degrees=[0,84],triangleCrossings=0,checked=list(fixed)))
    (OUT/"geometry.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("MODEL READY",row,flush=True)


if __name__=="__main__":
    main()

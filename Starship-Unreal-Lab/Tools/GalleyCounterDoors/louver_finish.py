"""Ease the ends of the four formed lips into the existing open door skin."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from GalleyCounterDoors.doors_c import FIELD_Y, LEVELS, LOUVER_X, OUT as UNDERLAY, export_meshes, verify
from forms import MIRROR, joined, material, mesh_object, RUBBER

OUT = UNDERLAY/"lip-finish"


def hood(z):
    # Outer draw, small hem and inner wall in section (outward, up). Across
    # the width both height and reach fade into the door next to the slit.
    section = [(-.18,2.92),(-.04,2.84),(.20,2.60),(.68,2.08),
               (1.42,1.37),(2.16,.69),(2.65,.22),(2.81,.035),
               (2.87,-.13),(2.86,-.31),(2.77,-.43),(2.63,-.46),
               (2.53,-.35),(2.58,-.24),(2.58,-.14),(2.36,.10),
               (1.55,.88),(.77,1.65),(.08,2.40),(-.19,2.63)]
    cheek = np.linspace(18.4,23.1,14)
    spans = np.concatenate((-cheek[::-1],cheek))
    rings = []
    for across in spans:
        t = max(0., min(1.,(23.1-abs(across))/4.7))
        ease = t*t*(3.-2.*t)
        ring = []
        for reach, height in section:
            end_slope = .85*((2.92-height)/3.38-.40)*(1.-ease)
            x = LOUVER_X + across + np.sign(across)*end_slope
            y = FIELD_Y-.145+(reach+.145)*(.012+.988*ease)
            h = z+.30+(height-.30)*(.52+.48*ease)
            ring.append((x,y,h))
        rings.append(ring)
    lip = mesh_object("Drawn end cheeks and hem",rings,material("mat_0001"),smooth=True)
    n = len(section)
    for edge in lip.data.edges:
        a,b = edge.vertices
        if a%n == b%n and a%n in (0,11,12,19):
            edge.use_edge_sharp = True
    return lip


def main():
    bpy.ops.wm.open_mainfile(filepath=str(UNDERLAY/"K01-Galley-Front-C.blend"))
    bpy.context.preferences.filepaths.save_version = 0
    import bmesh
    previous = json.loads((UNDERLAY/"geometry.json").read_bytes())["assets"]
    models, info = {}, {}
    for n,z in enumerate(LEVELS,1336):
        key = f"part_{n:05d}"
        ob = bpy.data.objects[key]
        # Keep the actual previously tested dark return, including its UVs.
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        delete = {v for f in bm.faces if f.material_index==1 for v in f.verts}
        assert delete and all(f.material_index==1 for v in delete for f in v.link_faces)
        bmesh.ops.delete(bm,geom=list(delete),context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.materials.pop(index=1)
        ob = joined([ob,hood(z)],RUBBER)
        ob.name = ob.data.name = key
        mats = [s.material.name for s in ob.material_slots]
        row = previous[key].copy()
        assert mats==row["slots"] and len(ob.data.uv_layers)==2
        ob.data.calc_loop_triangles()
        assert min(t.area for t in ob.data.loop_triangles)>1.e-9
        xyz = np.array([v.co[:] for v in ob.data.vertices])*MIRROR-row["pivot"]
        row.update(triangles=len(ob.data.loop_triangles),bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
        models[key],info[key] = ob,row
    checks = verify(bpy.data.objects)
    forward = lambda ob: max(-v.co.y for v in ob.data.vertices)
    lip_y = max(forward(ob) for ob in models.values())
    hinge_y = forward(bpy.data.objects["part_01420"])
    assert hinge_y-lip_y > .4
    checks.update(endTransitionLengthCm=4.7,lipReachFromWellCm=round(lip_y-FIELD_Y,3),
                  insideHingeEnvelopeCm=round(hinge_y-lip_y,3))
    (OUT/"fbx").mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Front-C.blend"))
    export_meshes(OUT/"fbx",models,info)
    (OUT/"geometry.json").write_text(json.dumps(dict(assets=info,formedFronts=checks),indent=2),encoding="utf8")
    print(checks,flush=True)


if __name__=="__main__":
    main()

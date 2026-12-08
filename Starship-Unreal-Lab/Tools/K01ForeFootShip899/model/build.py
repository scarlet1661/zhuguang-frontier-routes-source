"""Export the selected animated Blender assembly in native ship axes, grouped by rigid motion."""
from hashlib import sha256
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01ForeShoe893.model.build import io, prior, KEY

CASE = TOOLS.parent / "Automation/Evidence/K01ForeFootShip899"
INPUT = CASE.parent / "K01ForeFootFinish898/K01-A3-downlock-finish.blend"
ORIGIN = np.array([445., 180., -163.5])
AXES = np.array([1., -1., 1.])
PIVOTS = {"fixed": ORIGIN, "pad": ORIGIN, "slide bolt": ORIGIN,
          "arm-405": [405,180,-87], "arm-459": [459,180,-87],
          "ram": [382,180,-94], "rod": [415.05,180,-123.515]}
GROUP = "/Game/K01ForeFoot899"
NAMES = {"fixed":"Fixed", "pad":"Pad", "slide bolt":"Pin", "arm-405":"Link405",
         "arm-459":"Link459", "ram":"Cylinder", "rod":"Rod"}


def collect(obj):
    if obj.name.startswith("Original sole rubber"):
        assert obj.parent.name == "Motion / pad"
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    mat = ev.matrix_world
    rot = mat.to_3x3().inverted().transposed()
    pos = np.array([tuple(mat @ v.co) for v in mesh.vertices]) * (AXES*100) + ORIGIN
    normals = np.array([tuple((rot @ n.vector).normalized()) for n in mesh.corner_normals])*AXES
    ids = np.array([t.vertices[:] for t in mesh.loop_triangles])[:,[0,2,1]]
    loops = np.array([t.loops[:] for t in mesh.loop_triangles])[:,[0,2,1]]
    xyz = pos[ids]
    norm = normals[loops]
    uv = xyz[:,:,[0,1]] * .013 + xyz[:,:,[2,2]] * [.003,.006]
    material = [mesh.materials[t.material_index].name for t in mesh.loop_triangles]
    ev.to_mesh_clear()
    # Boolean cuts on the eyes can leave zero-area triangles in the author mesh.
    area = np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
    keep = area > .00004
    return np.concatenate((xyz,norm,uv,uv),axis=2)[keep],np.array(material)[keep]


def main():
    assert Path(bpy.data.filepath).samefile(INPUT)
    scene = bpy.context.scene
    scene.frame_set(1)
    groups = {}
    finishes = {}
    for role in PIVOTS:
        root = bpy.data.objects["Motion / "+role]
        surfaces = []
        names = []
        for obj in sorted(root.children,key=lambda ob:ob.name):
            faces, mats = collect(obj)
            surfaces.extend(faces)
            names.extend(mats)
        mesh = io.Surface()
        mesh.faces = surfaces
        slots = list(dict.fromkeys(names))
        for name in slots:
            mat = bpy.data.materials[name]
            shader = mat.node_tree.nodes.get("Principled BSDF")
            finishes[name] = dict(color=list(shader.inputs["Base Color"].default_value)[:3],
                                  rough=shader.inputs["Roughness"].default_value,
                                  metal=shader.inputs["Metallic"].default_value)
        mesh.slots = [slots.index(n) for n in names]
        groups[role] = (mesh,slots)
    CASE.mkdir(parents=True,exist_ok=True)
    tag = sha256(INPUT.read_bytes()).hexdigest()
    # Unique, stable slot names for the native material instances.
    palette = {n:"Foot"+str(i).zfill(2) for i,n in enumerate(sorted(finishes))}
    io.HERE = HERE
    rows = {}
    for role,(mesh,slots) in groups.items():
        key = "SM_K01_A3_"+NAMES[role]
        io.ASSET = GROUP
        io.ORIGINS[key] = np.asarray(PIVOTS[role],float)
        mats = {palette[n]:"/Game/K01ShellMatch830/Materials/MI_K01_Sage" for n in slots}
        rows[key] = io.register(key,mesh,mats,["UVMap","UV1"],tag,{"sourcePivotCm":list(PIVOTS[role])})
    # A3 replaces only the old rigid shoe fairing in the combined front shell.
    # Preserve all other triangles, both UV layers, and the existing material table.
    mesh,row,uv = prior.load("K01ForeShoe894",KEY)
    keep = json.loads((CASE.parent/"K01ForeShoe894/construction.json").read_bytes())["newFixedFrom"]
    assert len(mesh.faces)==80817 and keep==80641
    mesh.faces = mesh.faces[:keep]; mesh.slots = mesh.slots[:keep]
    io.ASSET = row["asset"].split("/Meshes/")[0]; io.ORIGINS[KEY] = np.array(row["pivotCm"])
    bpy.data.objects[KEY].name = "A3 study / local forward skin"
    rows[KEY] = io.register(KEY,mesh,row["slotAssets"],uv,row["sha256"],{"sourcePivotCm":row["pivotCm"]})
    (HERE/"manifest.json").write_text(json.dumps({"parts":rows,"materials":{palette[n]:v for n,v in finishes.items()}},indent=2))
    metrics = {}
    for f in (1,11,26,41):
        scene.frame_set(f)
        p = bpy.data.objects["Original sole rubber"]
        xyz = np.array([tuple(p.matrix_world @ Vector(v)) for v in p.bound_box])*(AXES*100)+ORIGIN
        metrics[str(f)] = dict(soleMinCm=xyz.min(0).tolist(),soleMaxCm=xyz.max(0).tolist())
    (CASE/"sole-positions.json").write_text(json.dumps(metrics,indent=2))

main()

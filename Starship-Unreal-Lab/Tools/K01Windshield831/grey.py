"""Render the final FBX in the forward assembly, isolating changed faces in the same cameras."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OLD = LAB / "Tools/K01ShellMatch830"
OUT = LAB / "Automation/Evidence/K01Windshield831/review"
KEY = "SM_K01_ForwardShell829"


def render():
    import bpy
    import numpy as np
    from mathutils import Vector
    sys.path.insert(0, str(LAB / "Tools/K01FacetedShell828"))
    from review_model import fbx, load, tri_data, triangle_keys

    sys.argv.append("--stern-r1")
    rows, parts, *_ = load()
    batches = defaultdict(set)
    for key, row in rows.items():
        if row["kind"] == "visual" and (row["sourcePath"].startswith("Kestrel/HullArmor/")
            or "part_02452" <= key <= "part_02466" or key in {"part_01821","part_01822","part_01823"}):
            batches[row["fbx"]].add(key)
    for file, ids in batches.items():
        parts.update(fbx.batch_models(LAB/"SourceData/FBX"/file, ids))
    art = LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
    parts.update(fbx.batch_models(art/"candidate-hood-surface-p6/fbx/part_02463.fbx"))
    for directory in (OLD/"shoulder", OLD/"stern", OLD/"forward", OLD/"gear", HERE/"model"):
        meta = json.loads((directory/"manifest.json").read_bytes())
        for key in meta.get("hideVisualIds", []):
            parts.pop(key, None)
        for key,spec in meta["parts"].items():
            path = directory / spec["fbx"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == spec["sha256"]
            parts.update(fbx.batch_models(path, {key}))
    old = fbx.batch_models(OLD/"forward"/(KEY+".fbx"), {KEY})[KEY]
    def tagged(part):
        alle = [part["slots"][i] for i in np.repeat(part["mat"], part["sizes"] - 2)]
        return list(zip(triangle_keys(part), alle))
    old_faces = set(tagged(old))
    variant = parts[KEY]
    new_faces = np.array([f not in old_faces for f in tagged(variant)])
    assert new_faces.any() and not new_faces.all()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    shades = {"K01_Ivory":.50, "K01_Graphite":.10, "K01_PressFrame":.19, "mat_0237":.08, "mat_0238":.13,
              "mat_0239":.50,"mat_0192":.065,"mat_0193":.065}
    gray = {}
    def material(slot,glass):
        tone = .065 if glass else shades.get(slot, .25)
        if "seal" in slot.lower() or "gasket" in slot.lower(): tone = .06
        if tone not in gray:
            m = bpy.data.materials.new(f"neutral {tone}"); m.use_nodes = True
            bs = m.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Base Color"].default_value = (tone,tone,tone,1)
            bs.inputs["Roughness"].default_value = .60
            gray[tone]=m
        return gray[tone]
    for key,p in parts.items():
        origin=rows.get(key,{}).get("origin",[0,0,0])
        v=p["V"]+np.asarray(origin)*[.01,-.01,.01]
        fi,ci=tri_data(p)
        slots=np.repeat(p["mat"], p["sizes"]-2)
        changed=new_faces if key==KEY else np.zeros(len(fi), bool)
        for separate,mask in ((False,~changed),(True,changed)):
            if not mask.any(): continue
            m=bpy.data.meshes.new(key)
            m.from_pydata(v.tolist(),[],fi[mask].tolist()); m.update()
            for slot in p["slots"]:
                m.materials.append(material(slot,key in {"part_01821","part_01822","part_01823"}))
            m.polygons.foreach_set("material_index",slots[mask].astype(np.int32))
            if p["N"] is not None:
                m.polygons.foreach_set("use_smooth",np.ones(np.count_nonzero(mask),dtype=bool))
                m.normals_split_custom_set(p["N"][ci[mask]].reshape(-1,3).tolist())
            ob=bpy.data.objects.new(key,m);scene.collection.objects.link(ob);ob["delta"]=separate
    target=Vector((8.0,0,1.7))
    for loc,power,size in [((11,-9,12),4900,9),((1,1,9),2700,7),((13,5,4),1550,5)]:
        l=bpy.data.lights.new("Softbox","AREA");l.energy=power;l.size=size
        ob=bpy.data.objects.new("Softbox",l);scene.collection.objects.link(ob);ob.location=loc
        ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
    scene.world=bpy.data.worlds.new("Studio");scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value=(.095,.101,.11,1);bg.inputs[1].default_value=.68
    cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Review"));scene.collection.objects.link(cam)
    scene.camera=cam;cam.data.type="ORTHO"
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage=940,520,100
    OUT.mkdir(exist_ok=True,parents=True)
    cameras=[("side",(8.4,-.95,1.70),(.31,-1,.27),7.9),("bow",(7.95,-.25,1.80),(.95,-.65,.58),8.65)]
    for name,aim,d,width in cameras:
        cam.location=Vector(aim)+Vector(d).normalized()*28
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.ortho_scale=width
        for separate in (False,True):
            for ob in scene.objects:
                if ob.type=="MESH": ob.hide_render=separate and not ob["delta"]
            scene.render.filepath=str(OUT/f"grey-{name}-{'delta' if separate else 'assembled'}.png")
            bpy.ops.render.render(write_still=True)
    receipt={"meshSha256":meta["parts"][KEY]["sha256"],"meshTriangles":len(new_faces),
             "changedTriangles":int(new_faces.sum()),"cameras":cameras}
    (OUT/"grey-inputs.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")


def plate():
    import review
    images=[]
    for angle,label in (("side","登船侧"),("bow","前斜")):
        for state,caption in (("assembled","装配灰模"),("delta","风挡改件")):
            images.append((f"{label}　·　{caption}",review.picture(OUT/f"grey-{angle}-{state}.png")))
    review.plate("windshield-grey.jpg",images,(750,415),2)


if __name__=="__main__":
    sys.path.insert(0,str(HERE))
    plate() if "--plate" in sys.argv else render()

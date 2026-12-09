"""Build/photograph the whole-room R24 revision on the verified offline model."""
import argparse
import importlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview

R23 = preview.FINAL
OUT = R23.parent.parent/"R24"
CANDIDATE = OUT/"K01-R24.blend"
R22 = preview.EVIDENCE/"K01HelmIntegration/craft-r22/assembly.json"
OLD_SHA = "99fdbe1f77f4f4ec18342393b2675efff01c96953cfe8cb88e5545eed9483f23"
# Ship centimetres in Blender's authoring frame. UE flips the second coordinate.
CAMERAS = {
    "whole": ((493,77,171),(784,-15,144),94),
    "rear": ((644,0,174),(444,50,144),94),
    "overhead": ((609,-55,151),(651,26,243),84),
    "wall": ((610,-47,162),(640,-219,152),83),
    "seat-deck": ((558,85,147),(707,-2,79),79),
    "port": ((679,12,169),(774,99,119),75),
    "stick": ((748,-12,149),(740,-33,116),52),
    "feet": ((745,8,119),(838,4,52),75),
    "joint": ((814,131,150),(859,84,117),56),
    "windscreen": ((669,15,175),(828,82,218),85),
    "wind-joint": ((736,154,186),(802,180,242),52),
    "wall-roots": ((603,-145,150),(634,-218,117),70),
    "door-top": ((513,-60,198),(457.9,-95,226.6),51),
    "door-shoe": ((507,77,201),(459.3,114,240),58),
    "pilot": ((725,0,187),(872,0,118),96),
    "brow": ((731,6,191),(862,0,147),66),
    "wall-bay": ((676,-193,158),(676,-224,157),52),
    "console-starboard": ((705,-4,168),(800,-186,112),78),
    "console-port": ((705,4,168),(800,186,112),78),
    "wall-port": ((610,47,162),(640,219,152),83),
    "sill-port": ((728,6,181),(748,205,112),74),
    "sill-starboard": ((728,-6,181),(748,-205,112),74),
    "panel-port": ((716,112,152),(753,173,107),50),
    "bin-starboard": ((716,-112,152),(753,-173,109),50),
    "door-side": ((566,62,184),(458,150,198),48),
    "fastener": ((492,116,174),(454.7,105.5,168.5),26),
    "door-low": ((566,62,120),(458,150,68),48),
    "under-shelf": ((640,-118,128),(585,-224,84),62),
    "axe": ((592,-168,102),(560,-224,84),44),
    "cushion-front": ((806,14,104),(755,0,68),46),
    "sill": ((521,-26,57),(447,-2,4),54),
}


def save_json(path, value):
    # The native worker may pick up the last manifest on the filesystem event.
    # Do not expose the final filename until the JSON is complete.
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as stream:
        tmp=Path(stream.name)
        stream.write((json.dumps(value,indent=2,ensure_ascii=False)+"\n").encode("utf8"))
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def read_json(path):
    return json.loads(path.read_bytes())


def merge_changes(previous, updates):
    merged = {r["object"]:dict(r) for r in previous}
    if len(merged)!=len(previous) or len(set(r["object"] for r in updates))!=len(updates):
        raise ValueError("An object has multiple owners in the same revision")
    for row in updates:
        name = row["object"]
        if name not in merged:
            merged[name] = dict(row)
        elif row["action"]=="edit" and row["module"]==merged[name]["module"] and merged[name]["action"]!="remove":
            continue  # Editing an R23 addition is still an addition relative to R22.
        elif row["action"]=="remove" and merged[name]["action"]=="add":
            del merged[name]
        else:
            raise ValueError(("Unexpected operation on a previous repair",name,row))
    return list(merged.values())


def build():
    source = Path(bpy.data.filepath)
    if source.resolve()!=(R23/"K01-R23.blend") or preview.digest(source)!=OLD_SHA:
        raise ValueError("R24 requires the reviewed R23 model")
    preview.select_visor(False)
    from r24_controls import build as controls
    original_names=set(bpy.context.scene.objects.keys())
    rows,findings = controls()
    # The sill and clearance-to-hardware are finished in two passes on the
    # same four sheet pieces. The native importer must receive each part once.
    junctions=importlib.import_module("r24_binnacle_refit").build()
    completed={r["object"]:r for r in rows}
    for r in junctions:
        earlier=completed.get(r["object"])
        if earlier is None:
            rows.append(r)
        elif not (earlier["module"]==r["module"] and earlier["action"]==r["action"]=="edit"):
            raise ValueError(("Unexpected second operation",earlier,r))
    other_modules=("r24_glass","r24_overhead","r24_sidewall","r24_seatdeck")
    for name in other_modules:
        rows.extend(importlib.import_module(name).build())
    bpy.context.view_layer.update()
    base = read_json(R22)
    for row in rows:
        ob = bpy.data.objects.get(row["object"])
        if row["action"]!="remove" and (not ob or ob.hide_render):
            raise ValueError(("Repair missing from scene",row))
    created={o.name for o in bpy.context.scene.objects if o.name not in original_names and o.type in {"MESH","CURVE","FONT"}}
    if created!={r["object"] for r in rows if r["action"]=="add"}:
        raise ValueError(("Unlisted newly created geometry",created^{r["object"] for r in rows if r["action"]=="add"}))
    bpy.context.preferences.filepaths.save_version=0
    if CANDIDATE.exists():
        prior=preview.digest(CANDIDATE)
        history=OUT/"iterations"/prior[:12]
        history.mkdir(parents=True,exist_ok=True)
        keep=[CANDIDATE,*[OUT/name for name in ("assembly-A.json","assembly-B.json","changes-r24.json","sight-check.json")]]
        for path in keep:
            if path.is_file() and not (history/path.name).exists():
                os.link(path,history/path.name)
    # Never save through a link to the previous evidence or to a file in use.
    # Same directory keeps the original relative texture paths meaningful.
    temporary=CANDIDATE.with_name("new-K01-R24.blend")
    if temporary.exists():
        raise ValueError("Unfinished previous save: "+str(temporary))
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary),compress=True)
    os.replace(temporary,CANDIDATE)
    ident = preview.digest(CANDIDATE)
    for variant in ("A","B"):
        previous = read_json(R23/f"geometry-check-{variant}.json")
        if previous["modelSHA256"]!=OLD_SHA:
            raise ValueError("Wrong offline baseline")
        changes = merge_changes(previous["changes"],[r for r in rows if r.get("variantOnly",variant)==variant])
        save_json(OUT/f"assembly-{variant}.json",
                  dict(source=str(CANDIDATE),sha256=ident,baseSource=base["source"],
                       baseSourceSHA256=base["sha256"],changes=changes,variant=variant,defaultVariant="A",
                       requiresSelectionBeforeExport=variant!="A",
                       retireVisuals=base["retireVisuals"],previewBaselineSHA256=OLD_SHA))
    save_json(OUT/"changes-r24.json",dict(source=str(CANDIDATE),sha256=ident,
                                         baseSourceSHA256=OLD_SHA,changes=rows,plenum=findings,
                                         authorship={name:preview.digest(HERE/(name+".py"))
                                                     for name in ("r24_controls","r24_binnacle_refit",*other_modules)}))


def photograph(names,baseline):
    expected = R23/"K01-R23.blend" if baseline else CANDIDATE
    if Path(bpy.data.filepath).resolve()!=expected:
        raise ValueError("Photograph from the saved assembly")
    record = {"sourceSHA256":preview.digest(expected),"frames":{}}
    destination = OUT/("before" if baseline else "renders")
    if (destination/"frames.json").is_file() and read_json(destination/"frames.json")["sourceSHA256"]!=record["sourceSHA256"]:
        destination=OUT/("renders-"+record["sourceSHA256"][:12])
    destination.mkdir(parents=True,exist_ok=True)
    receipt = destination/"frames.json"
    if receipt.is_file():
        old = read_json(receipt)
        if old["sourceSHA256"]!=record["sourceSHA256"]:
            raise ValueError("Keep images of different sources separate")
        record = old
    scene = preview.render_setup()
    cam = bpy.data.cameras.new("R24 review camera")
    obj = bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(obj)
    cam.sensor_fit="HORIZONTAL"
    cam.clip_start,cam.clip_end=.15,9000
    scene.camera=obj
    for name in names:
        deep=name.startswith("B-")
        preview.select_visor(deep)
        eye,aim,angle = CAMERAS[name.removeprefix("B-")]
        obj.location = eye
        obj.rotation_euler = (Vector(aim)-obj.location).to_track_quat("-Z","Y").to_euler()
        cam.angle = math.radians(angle)
        path = destination/(name+".png")
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        record["frames"][name]=dict(sha256=preview.digest(path),eye=eye,aim=aim,fov=angle,
                                    activeShade="B" if deep else "A")
        save_json(receipt,record)


if __name__=="__main__":
    args = argparse.ArgumentParser()
    args.add_argument("action",choices=("before","build","render"))
    args.add_argument("views",nargs="*")
    opt = args.parse_args(sys.argv[sys.argv.index("--")+1:])
    OUT.mkdir(parents=True,exist_ok=True)
    if opt.action=="build":
        build()
    else:
        photograph(opt.views,opt.action=="before")

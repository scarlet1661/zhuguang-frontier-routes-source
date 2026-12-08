# ART-GP-002 / 005B formal cargo labels (Claude): finish the staging folder - copy the scripts and raw previews in, write the graphic
# material parameters, the manifest (MAIN-163 contract revision 1 + SHA, read-only sources, assets, cells, checks) and SHA256SUMS.
# Run after label_atlas.py, build_label_quads.py, verify_quads.py, render_previews.py and the two board scripts.
# Usage: python package_labels.py <package root> <contract.json> <cases-dump.json>
import sys, os, json, shutil, hashlib, glob, datetime
ROOT, CONTRACT, DUMP = sys.argv[1:4]; ST = os.path.join(ROOT, "staging")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
for d in ("source/scripts", "previews/raw"): os.makedirs(os.path.join(ST, d), exist_ok=True)
for f in glob.glob(os.path.join(ROOT, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", "scripts", os.path.basename(f)))
for f in glob.glob(os.path.join(ROOT, "work", "renders", "*.png")): shutil.copy2(f, os.path.join(ST, "previews", "raw", os.path.basename(f)))
C = json.load(open(CONTRACT, encoding="utf-8")); T = json.load(open(os.path.join(ST, "data", "uv-table.json"), encoding="utf-8"))
V = json.load(open(os.path.join(ST, "data", "fbx-verify.json"), encoding="utf-8")); Q = json.load(open(os.path.join(ST, "data", "quads-build.json"), encoding="utf-8"))
MATP = {"slot": "MI_CargoLabel_Graphic", "shared": "one material for every label (P2 and P3, all goods)", "blendMode": "Opaque", "shadingModel": "DefaultLit",
        "twoSided": False, "castShadow": False, "depthTest": True, "alwaysOnTop": False,
        "baseColor": {"texture": "T_CargoLabel_Atlas_BC", "sRGB": True, "alpha": "none (opaque)",
                      "uv": "AtlasUV = CellUV.xy + UV0 * (CellUV.zw - CellUV.xy); CellUV = uv-table.json cells[<kind>.<good>].uv (Unreal top-left convention)",
                      "cellSelection": "per label instance, e.g. Custom Primitive Data 0-3 = (u0, v0, u1, v1); no material instance per crate needed",
                      "neutral": "cells[*.neutral] for unknown / mixed goods (blank Good / IconKey); never default to food"},
        "roughness": .62, "metallic": 0.0, "specular": .5, "normal": None, "emissive": None,
        "texture": {"size": T["size_px"], "pxPerCm": T["pxPerCm"], "compression": "default colour (BC1 / DXT1 is fine: opaque, flat colours)", "addressMode": "Clamp",
                    "mips": "cells are padded %d px by edge replication: mips up to level 5 never mix neighbouring cells" % T["gutter_px"]},
        "runtimeText": "not in this material: Codex draws the name / units with the installed font on the text plane 2 mm off the crate (contract textOffsetCm)"}
json.dump(MATP, open(os.path.join(ST, "data", "material.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
assets = {}
for kind in ("P2", "P3"):
    p = os.path.join(ST, Q[kind]["fbx"]); assets["SM_CargoLabel_" + kind] = {"fbx": Q[kind]["fbx"], "sha256": sha(p), "size_cm": Q[kind]["size_cm"], "triangles": 2, "vertices": 4,
        "frame": "Unreal cm; normal +X, viewer's right -Y, up +Z; origin = quad centre; scale 1; no offset baked (Codex adds 0.1 cm along the face normal)",
        "uv0": "(0,0) top-left .. (1,1) bottom-right as the viewer sees it (Unreal convention)", "slots": ["MI_CargoLabel_Graphic"],
        "collision": "NoCollision (no UCX / UBX, do not auto-generate)", "backFace": "none (single quad, no thickness)", "fbxFrame": "same exporter / frame as ART-GP-005 port pieces: raw FBX (x, -y, z) m = Unreal local",
        "verified": V["items"][kind]["pass"]}
man = {"id": "ART-GP-002-cargo-labels", "requirements": ["ART-GP-002 实体货签（可替换货签）", "ART-GP-005B 第 4 项 封装矿料可替换货签"],
       "author": "Claude", "date": datetime.date.today().isoformat(), "status": "delivered to staging - waiting for Codex acceptance; not installed",
       "contract": {"file": "Starship-Unreal-Lab/SourceData/CargoLabels163/contract.json", "task": C["task"], "revision": C["revision"], "sha256": sha(CONTRACT), "readOnly": True},
       "readOnlySources": {"crates": "SourceData/RuntimeCargo/FBX/batch_004.fbx + batch_005.fbx via cargo-label-proposal/v2-real-mesh/work/cases-dump.json (sha256 %s), previews only" % sha(DUMP),
                           "icons": T["iconSources"], "proposal": "cargo-label-proposal/v2-real-mesh (67bdb61), unchanged"},
       "assets": assets, "atlas": {"file": "textures/" + T["atlas"], "sha256": sha(os.path.join(ST, "textures", T["atlas"])), "size_px": T["size_px"], "pxPerCm": T["pxPerCm"],
                                    "gutter_px": T["gutter_px"], "cells": {k: {"uv": c["uv"], "rect_px": c["rect_px"], "iconKey": c["iconKey"]} for k, c in T["cells"].items()}},
       "material": "data/material.json", "uvTable": "data/uv-table.json",
       "notBaked": ["Chinese / any text", "units (1 U / 4 U)", "quality / fault / cold-chain state", "ownership"],
       "checks": {"atlas": T["qaSummary"], "fbxReadBack": {k: v["pass"] for k, v in V["items"].items()}},
       "unchanged": "no original crate mesh, material, collision, mechanism, Unreal Content / SourceData, Unity or save touched; nothing installed",
       "previews": sorted(os.path.relpath(f, ST).replace("\\", "/") for f in glob.glob(os.path.join(ST, "previews", "**", "*.png"), recursive=True)),
       "previewNote": "Blender Cycles CPU, real crate meshes, delivered FBX + atlas at contract placements; the Chinese / units on the labels are a MOCK of runtime text"}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and not f.endswith("SHA256SUMS.txt") and not f.endswith(".blend1"))
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, ST).replace("\\", "/")) for f in files))
print("PACKAGE_OK files", len(files), "manifest", sha(os.path.join(ST, "manifest.json"))[:8])

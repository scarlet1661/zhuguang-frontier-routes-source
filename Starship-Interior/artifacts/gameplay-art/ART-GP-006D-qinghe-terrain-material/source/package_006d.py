# ART-GP-006D (Claude): seal the terrain material sample pack - copy previews / render params / scripts, write manifest.json,
# FILELIST.json and SHA256SUMS.txt over everything in the staging. Never touches the 006C packs (their SHA256SUMS are only re-verified).
# The first-round comparison boards (before the parcel / base / field / wet-bank fixes) are kept as evidence in history/.
# Usage: python package_006d.py <006D dir> <006C batch dir> <renders subdir of work/>
import sys, os, json, glob, shutil, hashlib, datetime
D, QH, RSUB = sys.argv[1:4]; ST = os.path.join(D, "staging"); RD = os.path.join(D, "work", RSUB)
os.makedirs(os.path.join(ST, "history"), exist_ok=True)
for rnd in ("first", "second", "third"):
    for f in glob.glob(os.path.join(D, "work", "boards-%s-round" % rnd, "*.png")): shutil.copy2(f, os.path.join(ST, "history", "%s-round_%s" % (rnd, os.path.basename(f))))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
def verify(d):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (d, bad); return len(rows)
for d in ("previews", os.path.join("source", "scripts")): os.makedirs(os.path.join(ST, d), exist_ok=True)
for f in glob.glob(os.path.join(RD, "*.png")): shutil.copy2(f, os.path.join(ST, "previews"))
shutil.copy2(os.path.join(RD, "render-params.json"), os.path.join(ST, "data", "render-params.json"))
for f in glob.glob(os.path.join(D, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", "scripts"))
TS = json.load(open(os.path.join(ST, "data", "texture-stats.json"), encoding="utf-8")); SB = json.load(open(os.path.join(ST, "data", "sample-build.json"), encoding="utf-8"))
TEX = []
for f in sorted(glob.glob(os.path.join(ST, "textures", "*.png"))):
    n = os.path.basename(f); layer = n.split("_")[2]; kind = n.split("_")[3] if layer in TS["layers"] else None
    cs = "sRGB" if kind == "BC" else "linear"
    TEX.append({"file": rel(f), "sha256": sha(f), "colourSpace": cs, "tileM": TS["layers"][layer]["tileM"] if layer in TS["layers"] else (400 if "Macro" in n else 240),
                "role": {"BC": "base colour", "R": "roughness", "N": "tangent normal, DirectX (green = -Y)", "H": "height for blending only, 16-bit (range in texture-stats.json)"}.get(kind, "macro variation" if "Macro" in n else "field parcels")})
deps = [{"staging": "ART-GP-006C-qinghe/" + p, "sha256sumsSha256": sha(os.path.join(QH, p, "SHA256SUMS.txt")), "files": verify(os.path.join(QH, p)), "use": u}
        for p, u in (("staging-near-r2", "preview scene only (read, not modified)"), ("staging-far", "preview scene only (read, not modified)"), ("staging-near", "r1 files near-r2 refers to"))]
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r1", "task": "MAIN-180 follow-up: Qinghe terrain material sample (rock / field / wet on the existing vertex-colour contract) + greenhouse glass and river parameter tables",
       "status": "review-only", "statusNote": "a SAMPLE: textures, one Blender material, a test swatch and a UE recipe; nothing installed, no Unreal / Unity material created or changed, no terrain geometry, vertex colour, normal or collision changed; CPU previews only",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependsOn": deps,
       "vertexColourContract": "Col: R rock, G field, B wet (unchanged); base = what the weights leave", "textures": TEX, "texturesSource": "data/texture-sources.json (all generated here; nothing downloaded or extracted)",
       "material": {"blend": "source/ART-GP-006D_terrain_material.blend", "name": "M_QH_TerrainSample", "recipe": "data/material-recipe.json", "parameters": SB["parameters"]},
       "swatch": {"id": "SM_QH_MaterialSwatch", "fbxFile": "fbx/SM_QH_MaterialSwatch.fbx", "fbxSha256": sha(os.path.join(ST, "fbx", "SM_QH_MaterialSwatch.fbx")), "reviewObjFile": "obj/SM_QH_MaterialSwatch.obj",
                  "reviewObjSha256": sha(os.path.join(ST, "obj", "SM_QH_MaterialSwatch.obj")), "triangleCount": SB["swatch"]["triangles"], "materialSlots": ["M_QH_TerrainSample"], "pivot": "centre of the strip (local 0, 0, 0)",
                  "fbxConvention": "raw FBX vertices in metres, exact quarter turn (x, y, z) -> (y, -x, z), UnitScaleFactor 100, as the 006C pieces", "collisionRole": "none - a material test strip, not a game piece", "bands": SB["swatch"]["bands"],
                  "readBack": {"file": "data/swatch-verify.json", "passed": json.load(open(os.path.join(ST, "data", "swatch-verify.json"), encoding="utf-8"))["passed"]}},
       "glassWater": "data/glass-water-params.json", "views": sorted(rel(f) for f in glob.glob(os.path.join(ST, "previews", "*.png"))), "viewsParams": "data/render-params.json",
       "boards": sorted(rel(f) for f in glob.glob(os.path.join(ST, "boards", "*.png"))),
       "history": {"files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "history", "*.png"))), "note": "earlier comparison boards kept as the failure record - first round: honeycomb parcels, orange base, dark fields, water-filled wet close-up with black puddle discs; second round: polka-dot puddles on the wet ground; third round: puddles turned to mud by the material still showed as smooth repeating ovals"},
       "acceptanceState": "CPU sample self-checked (seams, tile contrast, before / after) - awaiting Codex GPU look and UE recipe build"}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f and not f.endswith(".blend1"))
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PACKAGE_006D_OK", len(allf), {d: sum(1 for f in files if rel(f).startswith(d + "/")) for d in ("textures", "data", "source", "fbx", "obj", "previews", "boards")})

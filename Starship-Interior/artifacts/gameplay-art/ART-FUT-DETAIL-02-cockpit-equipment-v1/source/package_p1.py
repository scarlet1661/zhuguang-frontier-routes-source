# ART-FUT-DETAIL-02 P1 (Claude): assemble the frozen staging-p1 package from the work outputs. Refuses to touch an existing staging-p1.
# Copies (never moves) the editable .blend + textures, the 27 FBX, the reports, the review pictures and the sources; writes the source-node
# mapping (CSV + manifest), the proposal list, manifest.json, FILELIST.txt and SHA256SUMS.txt. README.md is written by hand beforehand
# (work/README-p1.md) and copied in. Nothing goes to Unreal, Unity, older packages or saves.
# Usage: python package_p1.py <kit dir> <work run dir> <Starship-Unreal-Lab dir> <fbx_raw dir>
import sys, os, json, shutil, hashlib, glob, csv
KIT, RUN, LAB, FBXRAW = sys.argv[1:5]; ST = os.path.join(KIT, "staging-p1")
if os.path.exists(ST): raise SystemExit("staging-p1 exists already: frozen, not touched")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); return rel
CONP = os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"); CON = json.load(open(CONP, encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"] + CON["protectedParts"]}; P1 = CON["groups"]["P1_centre_display_shell"]
CHK = json.load(open(os.path.join(RUN, "check", "p1-check.json"), encoding="utf-8")); BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))
BAK = json.load(open(os.path.join(RUN, "final", "data", "bake-report.json"), encoding="utf-8")); PIV = json.load(open(os.path.join(RUN, "pivot", "pivot-control.json"), encoding="utf-8"))
if not (CHK["pass"] and PIV["pass"]): raise SystemExit("checks not passing: %s / pivot %s" % (CHK["failures"], PIV["pass"]))
os.makedirs(ST)
cp(os.path.join(RUN, "final", "blend", "K01_CockpitEquipment_P1.blend"), "blend/K01_CockpitEquipment_P1.blend")
for f in sorted(glob.glob(os.path.join(RUN, "final", "textures", "*.png"))): cp(f, "textures/" + os.path.basename(f))
for f in sorted(glob.glob(os.path.join(RUN, "fbx", "*.fbx"))): cp(f, "fbx/" + os.path.basename(f))
cp(os.path.join(RUN, "data", "build-report.json"), "data/build-report.json"); cp(os.path.join(RUN, "final", "data", "bake-report.json"), "data/bake-report.json")
cp(os.path.join(RUN, "check", "p1-check.json"), "data/p1-check.json"); cp(os.path.join(RUN, "pivot", "pivot-control.json"), "data/pivot-control.json")
for f in sorted(glob.glob(os.path.join(RUN, "render", "*.png"))) + [os.path.join(RUN, "render", "render-log.json")]: cp(f, "previews/renders/" + os.path.basename(f))
for f in sorted(glob.glob(os.path.join(RUN, "boards", "*"))): cp(f, "previews/boards/" + os.path.basename(f))
for f in ("p1_build.py", "p1_check.py", "p1_bake.py", "p1_pivot_control.py", "p1_render.py", "p1_compose.py", "package_p1.py"): cp(os.path.join(KIT, "source", f), "source/" + f)
cp(os.path.join(FBXRAW, "fbx_raw.py"), "source/fbx_raw.py")
ZN = {0: "coat_light", 1: "coat_dark", 2: "bare_metal", 3: "rubber"}; ROWS = []
for pid in P1:
    ref = REF[pid]; lods = BLD["parts"][pid]["lods"]
    for l in range(3):
        n = lods["LOD%d" % l]["name"]; f = CHK["files"][n]
        ROWS.append({"sourceId": ref["sourceId"], "partId": pid, "sourceName": ref["name"], "role": f["role"], "lod": l, "fbx": "fbx/%s.fbx" % n, "triangles": f["triangles"],
                     "originalTriangles": ref["triangles"], "materialSlot": "MI_K01_EquipA", "originUeCm": ref["origin"], "lclRotation": f["lcl"]["Lcl Rotation"]})
with open(os.path.join(ST, "data", "p1-mapping.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(ROWS[0])); w.writeheader(); [w.writerow(r) for r in ROWS]
PROP = json.load(open(os.path.join(KIT, "work", "proposals-p1.json"), encoding="utf-8")); json.dump(PROP, open(os.path.join(ST, "data", "proposals-p1.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
HIST = json.load(open(os.path.join(KIT, "work", "failure-history-p1.json"), encoding="utf-8"))
MAN = {"request": "ART-FUT-DETAIL-02 Kestrel K-01 cockpit equipment refinement, batch P1 centre display shell (9 of 40 parts)", "author": "Claude", "date": "2026-10-27",
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json", "sha256": sha(CONP)},
       "status": "staged for Codex acceptance; nothing written into Unreal, Unity, older packages or saves", "engineTested": False,
       "renders": "Blender Cycles CPU review pictures (same camera, same exposure, before / after); not Unreal and not GPU passes",
       "mapping": ROWS, "triangles": CHK["triangles"], "materialSlotsPerPart": 1, "textureSets": {"used": 1, "of": 2, "atlas": "A 2048, P1 = left half u 0..0.5, right half reserved for P2"},
       "textures": {"textures/T_K01_EquipA_BaseColor.png": "sRGB", "textures/T_K01_EquipA_Normal.png": "linear, tangent space, DirectX (green down)",
                    "textures/T_K01_EquipA_ORM.png": "linear, R AO / G roughness / B metallic"}, "zones": BAK["zones"],
       "checks": {"pass": CHK["pass"], "display": CHK["display"], "uvAtlas": CHK["uvAtlasP1"], "coplanarPairs": len(CHK["coplanar"]), "pivotControl": PIV["pass"],
                  "outsideOwnBoxCmMax": max(f["outsideOwnBoxCm"] for f in CHK["files"].values()), "lod": CHK["lod"]},
       "contacts": {n: [{"with": r["name"], "kind": r["kind"]} for r in rows] for n, rows in CHK["contacts"].items()},
       "proposals": "data/proposals-p1.json", "failureHistory": HIST,
       "reproduce": ["blender -b --factory-startup --python source/p1_build.py -- <Starship-Unreal-Lab> <dir of fbx_raw.py> <out>",
                     "python source/p1_check.py <Starship-Unreal-Lab> <dir of fbx_raw.py> <out>/fbx <out>/check/p1-check.json",
                     "blender -b --factory-startup <out>/blend/K01_CockpitEquipment_P1.blend --python source/p1_bake.py -- <out>/final",
                     "blender -b --factory-startup --python source/p1_pivot_control.py -- <Starship-Unreal-Lab> <dir of fbx_raw.py> <out>/pivot",
                     "blender -b --factory-startup <out>/final/blend/K01_CockpitEquipment_P1.blend --python source/p1_render.py -- <out>/render",
                     "python source/p1_compose.py <out>/render <out>/final/textures <out>/boards"]}
json.dump(MAN, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def kind_zh(k):                                             # contact labels of p1_check.py in Chinese for the README
    for a, b in (("embedded/intersecting", "嵌入/相交"), ("touching (<= 0.05 cm)", "贴合 ≤0.05 cm"), ("gap ", "间隙 "), (" (as before)", "（同原件）"), (" (was: ", "（原："), ("cm)", "cm）")): k = k.replace(a, b)
    return k
F0 = {f["part"]: (n, f) for n, f in CHK["files"].items() if f["lod"] == 0}
FILL = {"MAPPING": "\n".join("| %s | %s %s | %s | %d | %d / %d / %d |" % (REF[p]["sourceId"], p, REF[p]["name"], F0[p][1]["role"], REF[p]["triangles"],
                                 *[BLD["parts"][p]["lods"]["LOD%d" % l]["triangles"] for l in range(3)]) for p in P1),
        "PIVOT": "9/9 顶点差 ≤ %.1e cm，Lcl 平移/旋转/缩放全部一致" % max(r["maxVertexDiffCm"] for r in PIV["parts"].values()),
        "BOX": "%.4f" % MAN["checks"]["outsideOwnBoxCmMax"], "RAYS": "%d" % CHK["display"]["textRays"], "ASPECT": "%.1f" % max(f["maxAspect"] for f in CHK["files"].values()),
        "CONTACTS": "\n".join("  - %s：%s" % (F0[p][1]["role"], "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in CHK["contacts"][F0[p][0]])) for p in P1),
        "DENS": "%.1f" % min(f["texelDensitySeenFacesPxPerCm2048"] for _, f in F0.values()), "COVER": "%.1f %%" % (100 * CHK["uvAtlasP1"]["coveredFractionOfHalf"]),
        "GAP": "≥ %s" % str(CHK["uvAtlasP1"]["closestIslandsPx2048"]).lstrip(">"),
        "LOD": "| 部件 | LOD1 面数 / 最大偏差 cm | LOD2 面数 / 最大偏差 cm |\n|---|---|---|\n" + "\n".join("| %s | %d / %.2f | %d / %.2f |" % (F0[p][1]["role"], CHK["lod"][F0[p][0]]["LOD1"],
                CHK["lod"][F0[p][0]]["LOD1MaxDeviationCm"], CHK["lod"][F0[p][0]]["LOD2"], CHK["lod"][F0[p][0]]["LOD2MaxDeviationCm"]) for p in P1),
        "T0": str(CHK["triangles"]["P1"]["0"]), "T1": str(CHK["triangles"]["P1"]["1"]), "T2": str(CHK["triangles"]["P1"]["2"])}
txt = open(os.path.join(KIT, "work", "README-p1.md"), encoding="utf-8").read()
for k, v in FILL.items(): txt = txt.replace("@@%s@@" % k, v)
if "@@" in txt: raise SystemExit("README placeholder left: " + txt[txt.index("@@"):txt.index("@@") + 20])
open(os.path.join(ST, "README.md"), "w", encoding="utf-8", newline="\n").write(txt)
files = sorted(os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/") for dp, _, fs in os.walk(ST) for f in fs)
with open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s\t%d\n" % (r, os.path.getsize(os.path.join(ST, r))))
files = sorted(files + ["FILELIST.txt"])
with open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s  %s\n" % (sha(os.path.join(ST, r)), r))
print("P1_PACKAGE_OK", len(files) + 1, "files", sha(os.path.join(ST, "SHA256SUMS.txt")))

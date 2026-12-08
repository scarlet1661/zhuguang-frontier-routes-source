# ART-FUT-DETAIL-02 display shells (Claude): assemble the frozen staging-<batch> package (P2) from the work outputs; derived from
# package_p1.py of staging-p1. Refuses an existing staging dir and any failed precondition: shell_check pass, pivot control pass, atlas
# proof pass (kept half identical to the frozen earlier batch), no pressed-back vertex and no non-planar polygon in the build report.
# Copies (never moves) the editable .blend, the composed atlas, the 27 FBX, reports, review pictures and sources; writes the mapping
# CSV, proposals, README (template work/README-p2.md filled from the reports), manifest.json, FILELIST.txt and SHA256SUMS.txt.
# Usage: python package_shell.py <kit dir> <work run dir> <Starship-Unreal-Lab dir> <fbx_raw dir> <P2>
import sys, os, json, shutil, hashlib, glob, csv
KIT, RUN, LAB, FBXRAW, BATCH = sys.argv[1:6]; b = BATCH.lower(); ST = os.path.join(KIT, "staging-" + b)
if os.path.exists(ST): raise SystemExit("%s exists already: frozen, not touched" % ST)
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for x in iter(lambda: f.read(1 << 20), b""): h.update(x)
    return h.hexdigest()
CONP = os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"); CON = json.load(open(CONP, encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"] + CON["protectedParts"]}; GROUP = {"P2": "P2_left_display_shell"}[BATCH]; IDS = CON["groups"][GROUP]
CHK = json.load(open(os.path.join(RUN, "check", "%s-check.json" % b), encoding="utf-8")); BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))
BAK = json.load(open(os.path.join(RUN, "final", "data", "bake-report.json"), encoding="utf-8")); PIV = json.load(open(os.path.join(RUN, "pivot", "pivot-control.json"), encoding="utf-8"))
ATL = json.load(open(os.path.join(RUN, "final", "data", "atlas-proof.json"), encoding="utf-8"))
trim = max(t["maxCm"] for p in BLD["parts"].values() for t in p["cornerTrim"].values()); npl = max(v for p in BLD["parts"].values() for v in p["maxPolygonNonPlanarityCm"].values())
if not (CHK["pass"] and PIV["pass"] and ATL["pass"] and trim == 0 and npl == 0): raise SystemExit("precondition failed: check %s pivot %s atlas %s trim %s nonplanar %s" % (CHK["pass"], PIV["pass"], ATL["pass"], trim, npl))
os.makedirs(ST)
def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); return rel
cp(os.path.join(RUN, "final", "blend", "K01_CockpitEquipment_%s.blend" % BATCH), "blend/K01_CockpitEquipment_%s.blend" % BATCH)
for f in sorted(glob.glob(os.path.join(RUN, "final", "textures", "*.png"))): cp(f, "textures/" + os.path.basename(f))
for f in sorted(glob.glob(os.path.join(RUN, "fbx", "*.fbx"))): cp(f, "fbx/" + os.path.basename(f))
for src, rel in ((os.path.join(RUN, "data", "build-report.json"), "data/build-report.json"), (os.path.join(RUN, "final", "data", "bake-report.json"), "data/bake-report.json"),
                 (os.path.join(RUN, "final", "data", "atlas-proof.json"), "data/atlas-proof.json"), (os.path.join(RUN, "check", "%s-check.json" % b), "data/%s-check.json" % b),
                 (os.path.join(RUN, "pivot", "pivot-control.json"), "data/pivot-control.json")): cp(src, rel)
for f in sorted(glob.glob(os.path.join(RUN, "render", "*.png"))) + [os.path.join(RUN, "render", "render-log.json")]: cp(f, "previews/renders/" + os.path.basename(f))
for f in sorted(glob.glob(os.path.join(RUN, "boards", "*"))): cp(f, "previews/boards/" + os.path.basename(f))
for f in ("shell_build.py", "shell_check.py", "shell_bake.py", "shell_atlas.py", "shell_pivot_control.py", "shell_render.py", "shell_compose.py", "package_shell.py"): cp(os.path.join(KIT, "source", f), "source/" + f)
cp(os.path.join(FBXRAW, "fbx_raw.py"), "source/fbx_raw.py")
ROWS = []
for pid in IDS:
    for l in range(3):
        n = BLD["parts"][pid]["lods"]["LOD%d" % l]["name"]; f = CHK["files"][n]
        ROWS.append({"sourceId": REF[pid]["sourceId"], "partId": pid, "sourceName": REF[pid]["name"], "role": f["role"], "lod": l, "fbx": "fbx/%s.fbx" % n, "triangles": f["triangles"],
                     "originalTriangles": REF[pid]["triangles"], "materialSlot": "MI_K01_EquipA", "originUeCm": REF[pid]["origin"], "lclRotation": f["lcl"]["Lcl Rotation"]})
with open(os.path.join(ST, "data", "%s-mapping.csv" % b), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(ROWS[0])); w.writeheader(); [w.writerow(r) for r in ROWS]
cp(os.path.join(KIT, "work", "proposals-%s.json" % b), "data/proposals-%s.json" % b); HIST = json.load(open(os.path.join(KIT, "work", "failure-history-%s.json" % b), encoding="utf-8"))
P1ST = os.path.join(KIT, "staging-p1")
MAN = {"request": "ART-FUT-DETAIL-02 Kestrel K-01 cockpit equipment refinement, batch %s (9 of 40 parts)" % BATCH, "author": "Claude", "date": "2026-10-27",
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json", "sha256": sha(CONP)},
       "status": "staged for Codex acceptance; nothing written into Unreal, Unity, older packages or saves; staging-p1 untouched", "engineTested": False,
       "renders": "Blender Cycles CPU review pictures (same camera, same exposure, before / after); not Unreal and not GPU passes",
       "mapping": ROWS, "triangles": CHK["triangles"], "materialSlotsPerPart": 1,
       "atlas": {"name": "A", "version": "P1 left half + P2 right half", "keptHalfSource": {"package": "staging-p1", "sha256SumsSha256": sha(os.path.join(P1ST, "SHA256SUMS.txt"))},
                 "proof": "data/atlas-proof.json", "install": "replaces the same-named maps of staging-p1; the P1 texels are unchanged"},
       "textures": {"textures/T_K01_EquipA_BaseColor.png": "sRGB", "textures/T_K01_EquipA_Normal.png": "linear, tangent space, DirectX (green down)",
                    "textures/T_K01_EquipA_ORM.png": "linear, R AO / G roughness / B metallic"}, "zones": BAK["zones"],
       "checks": {"pass": CHK["pass"], "display": CHK["display"], "uvAtlas": CHK["uvAtlas"], "coplanarPairs": len(CHK["coplanar"]), "pivotControl": PIV["pass"], "atlasProof": ATL["pass"],
                  "outsideOwnBoxCmMax": max(f["outsideOwnBoxCm"] for f in CHK["files"].values()), "cornerTrimMaxCm": trim, "polygonNonPlanarityMaxCm": npl, "lod": CHK["lod"]},
       "contacts": {n: [{"with": r["name"], "kind": r["kind"]} for r in rows] for n, rows in CHK["contacts"].items()},
       "proposals": "data/proposals-%s.json" % b, "failureHistory": HIST,
       "reproduce": ["blender -b --factory-startup --python source/shell_build.py -- <Starship-Unreal-Lab> <dir of fbx_raw.py> <out> %s" % BATCH,
                     "python source/shell_check.py <Starship-Unreal-Lab> <dir of fbx_raw.py> <out>/fbx <out>/check/%s-check.json %s" % (b, BATCH),
                     "blender -b --factory-startup <out>/blend/K01_CockpitEquipment_%s.blend --python source/shell_bake.py -- <out>/final %s" % (BATCH, BATCH),
                     "python source/shell_atlas.py <staging-p1>/textures <out>/final/bakehalf <out>/final/textures %s <out>/final/data/atlas-proof.json" % BATCH,
                     "blender -b --factory-startup --python source/shell_pivot_control.py -- <Starship-Unreal-Lab> <dir of fbx_raw.py> <out>/pivot %s" % GROUP,
                     "blender -b --factory-startup <out>/final/blend/K01_CockpitEquipment_%s.blend --python source/shell_render.py -- <out>/render %s" % (BATCH, BATCH),
                     "python source/shell_compose.py <out>/render <out>/final/textures <out>/boards %s" % BATCH]}
json.dump(MAN, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def kind_zh(k):
    for a, z in (("embedded/intersecting", "嵌入/相交"), ("touching (<= 0.05 cm)", "贴合 ≤0.05 cm"), ("gap ", "间隙 "), (" (as before)", "（同原件）"), (" (was: ", "（原："), ("cm)", "cm）")): k = k.replace(a, z)
    return k
F0 = {f["part"]: (n, f) for n, f in CHK["files"].items() if f["lod"] == 0}; T = CHK["triangles"]["byLod"]
p1chk = json.load(open(os.path.join(P1ST, "data", "p1-check.json"), encoding="utf-8"))["triangles"]["P1"]
FILL = {"MAPPING": "\n".join("| %s | %s %s | %s | %d | %d / %d / %d |" % (REF[p]["sourceId"], p, REF[p]["name"], F0[p][1]["role"], REF[p]["triangles"], *[BLD["parts"][p]["lods"]["LOD%d" % l]["triangles"] for l in range(3)]) for p in IDS),
        "PIVOT": "9/9 顶点差 ≤ %.1e cm，Lcl 平移/旋转/缩放全部一致" % max(r["maxVertexDiffCm"] for r in PIV["parts"].values()), "BOX": "%.4f" % MAN["checks"]["outsideOwnBoxCmMax"],
        "TRIM": "27 个网格回压顶点 0 个、最大回压 %.4f cm，三角化前最大多边形不共面 %.6f cm" % (trim, npl), "RAYS": "%d" % CHK["display"]["textRays"],
        "CONTACTS": "\n".join("  - %s：%s" % (F0[p][1]["role"], "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in CHK["contacts"][F0[p][0]])) for p in IDS),
        "ASPECT": "%.1f" % max(f["maxAspect"] for f in CHK["files"].values()),
        "ATLAS": "；".join("%s 左半不同值 %d、MD5 %s" % (n.replace("T_K01_EquipA_", "").replace(".png", ""), m["keptHalfDifferingValues"], "一致" if m["keptHalfMd5Frozen"] == m["keptHalfMd5New"] else "不一致") for n, m in ATL["maps"].items()),
        "DENS": "%.1f" % min(f["texelDensitySeenFacesPxPerCm2048"] for _, f in F0.values()), "COVER": "%.1f %%" % (100 * CHK["uvAtlas"]["coveredFractionOfHalf"]), "GAP": "≥ %s" % str(CHK["uvAtlas"]["closestIslandsPx2048"]).lstrip(">"),
        "LOD": "| 部件 | LOD1 面数 / 最大偏差 cm | LOD2 面数 / 最大偏差 cm |\n|---|---|---|\n" + "\n".join("| %s | %d / %.2f | %d / %.2f |" % (F0[p][1]["role"], CHK["lod"][F0[p][0]]["LOD1"], CHK["lod"][F0[p][0]]["LOD1MaxDeviationCm"], CHK["lod"][F0[p][0]]["LOD2"], CHK["lod"][F0[p][0]]["LOD2MaxDeviationCm"]) for p in IDS),
        "T0": str(T["0"]), "T1": str(T["1"]), "T2": str(T["2"]), "T1SUM": str(p1chk["1"] + T["1"]), "T2SUM": str(p1chk["2"] + T["2"])}
txt = open(os.path.join(KIT, "work", "README-%s.md" % b), encoding="utf-8").read()
for k, v in FILL.items(): txt = txt.replace("@@%s@@" % k, v)
if "@@" in txt: raise SystemExit("README placeholder left: " + txt[txt.index("@@"):txt.index("@@") + 20])
open(os.path.join(ST, "README.md"), "w", encoding="utf-8", newline="\n").write(txt)
files = sorted(os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/") for dp, _, fs in os.walk(ST) for f in fs)
with open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s\t%d\n" % (r, os.path.getsize(os.path.join(ST, r))))
files = sorted(files + ["FILELIST.txt"])
with open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s  %s\n" % (sha(os.path.join(ST, r)), r))
print("SHELL_PACKAGE_OK", BATCH, len(files) + 1, "files", sha(os.path.join(ST, "SHA256SUMS.txt")))

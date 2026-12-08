# ART-FUT-DETAIL-03 (Claude): assemble one frozen batch staging-<p1..p4> from one work run (derived from ART-FUT-DETAIL-02 package_p34.py).
# Refuses an existing staging dir and any failed precondition: d03_check pass, pivot control pass, no pressed-back vertex, polygon
# non-planarity <= 1e-4 cm (float noise), a complete render log. Nothing goes to Unreal / Unity / saves.
# Usage: python package_d03.py <kit dir> <work run dir> <Starship-Unreal-Lab dir> <fbx_raw dir> <group> <TAG> <atlas letter>
import sys, os, json, shutil, hashlib, glob, csv
KIT, RUN, LAB, FBXRAW, GROUP, TAG, AT = sys.argv[1:8]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for x in iter(lambda: f.read(1 << 20), b""): h.update(x)
    return h.hexdigest()
CONP = os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"); CON = json.load(open(CONP, encoding="utf-8")); REF = {p["id"]: p for p in CON["referenceParts"]}
CHK = json.load(open(os.path.join(RUN, "d03-check.json"), encoding="utf-8")); BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))
BAK = json.load(open(os.path.join(RUN, "final", "data", "bake-report.json"), encoding="utf-8")); PIV = json.load(open(os.path.join(RUN, "pivot-" + TAG, "pivot-control.json"), encoding="utf-8"))
RL = json.load(open(os.path.join(RUN, "render", "render-log.json"), encoding="utf-8")); ids = CON["groups"][GROUP]
trim = max(t["maxCm"] for p in BLD["parts"].values() for t in p["cornerTrim"].values()); npl = max(v for p in BLD["parts"].values() for v in p["maxPolygonNonPlanarityCm"].values())
pngs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(RUN, "render", "*.png")))
if not (CHK["pass"] and PIV["pass"] and trim == 0 and npl <= 1e-4 and sorted(r["file"] for r in RL["renders"]) == pngs):
    raise SystemExit("precondition failed: check %s pivot %s trim %s nonplanar %s renders logged/on disk %d/%d" % (CHK["pass"], PIV["pass"], trim, npl, len(RL["renders"]), len(pngs)))
ST = os.path.join(KIT, "staging-" + TAG.lower())
if os.path.exists(ST): raise SystemExit("%s exists already: frozen, not touched" % ST)
os.makedirs(ST)
def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); return rel
cp(os.path.join(RUN, "final", "blend", "D03_Workbay_%s.blend" % TAG), "blend/D03_Workbay_%s.blend" % TAG)
for f in sorted(glob.glob(os.path.join(RUN, "final", "textures", "*.png"))): cp(f, "textures/" + os.path.basename(f))
names = {BLD["parts"][p]["lods"]["LOD%d" % l]["name"] for p in ids for l in range(3)}
for n in sorted(names): cp(os.path.join(RUN, "fbx", n + ".fbx"), "fbx/%s.fbx" % n)
for src, rel in ((os.path.join(RUN, "data", "build-report.json"), "data/build-report.json"), (os.path.join(RUN, "final", "data", "bake-report.json"), "data/bake-report.json"),
                 (os.path.join(RUN, "d03-check.json"), "data/d03-check.json"), (os.path.join(RUN, "pivot-" + TAG, "pivot-control.json"), "data/pivot-control.json"),
                 (os.path.join(KIT, "work", "out", "inv", "%s-inventory.json" % TAG.lower()), "data/%s-inventory.json" % TAG.lower())): cp(src, rel)
for f in pngs + ["render-log.json"]: cp(os.path.join(RUN, "render", f), "previews/renders/" + f)
for f in sorted(glob.glob(os.path.join(RUN, "boards", "*"))): cp(f, "previews/boards/" + os.path.basename(f))
for f in ("d03_geom.py", "d03_inventory.py", "d03_survey_render.py", "d03_build.py", "d03_check.py", "d03_bake.py", "d03_pivot_control.py", "d03_render.py", "d03_compose.py", "package_d03.py"):
    cp(os.path.join(KIT, "source", f), "source/" + f)
cp(os.path.join(FBXRAW, "fbx_raw.py"), "source/fbx_raw.py")
rows = []
for p in ids:
    for l in range(3):
        n = BLD["parts"][p]["lods"]["LOD%d" % l]["name"]; f = CHK["files"][n]
        rows.append({"sourceId": REF[p]["sourceId"], "partId": p, "sourceName": REF[p]["name"], "role": BLD["parts"][p]["role"], "lod": l, "fbx": "fbx/%s.fbx" % n, "triangles": f["triangles"],
                     "originalTriangles": REF[p]["triangles"], "materialSlot": "MI_D03_Workbay" + AT, "originalSlot": REF[p]["slots"][0], "originUeCm": REF[p]["origin"], "lclRotation": f["lcl"]["Lcl Rotation"]})
with open(os.path.join(ST, "data", "%s-mapping.csv" % TAG.lower()), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); [w.writerow(r) for r in rows]
SH = {rel: sha(os.path.join(ST, rel)) for rel in ["blend/D03_Workbay_%s.blend" % TAG] + ["textures/" + os.path.basename(f) for f in sorted(glob.glob(os.path.join(RUN, "final", "textures", "*.png")))]}
MAN = {"request": "ART-FUT-DETAIL-03 workbay / cargo equipment refinement, batch %s %s (%d parts)" % (TAG, GROUP, len(ids)), "author": "Claude", "date": "2026-10-28",
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-cargo-equipment.json", "sha256": sha(CONP)},
       "status": "staged for Codex acceptance; nothing written into Unreal, Unity, older packages or saves", "engineTested": False, "gpuVerified": False,
       "renders": "Blender Cycles CPU review pictures (same camera, same exposure); not Unreal and not GPU passes", "mapping": rows,
       "triangles": {"byLod": CHK["triangles"]["byLod"], "original": CHK["triangles"]["original"], "suiteBudget": CON["budgets"]},
       "material": {"slot": "MI_D03_Workbay" + AT, "slotsPerPart": 1, "twoSided": False, "blendMode": "opaque", "culling": "back faces culled (one-sided)", "originalSharedMaterialsChanged": False},
       "atlas": {"name": "Workbay" + AT, "resolution": 2048, "sha256": {k: v for k, v in SH.items() if k.startswith("textures/")}},
       "textures": {"textures/T_D03_Workbay%s_BaseColor.png" % AT: "sRGB", "textures/T_D03_Workbay%s_Normal.png" % AT: "linear, tangent space, DirectX (green down)",
                    "textures/T_D03_Workbay%s_ORM.png" % AT: "linear, R AO / G roughness / B metallic"},
       "editableBlend": {"path": "blend/D03_Workbay_%s.blend" % TAG, "sha256": SH["blend/D03_Workbay_%s.blend" % TAG]}, "zones": BAK["zones"],
       "checks": {"pass": CHK["pass"], "uvAtlas": CHK["uvAtlas"], "pivotControl": PIV["pass"], "outsideOwnBoxCmMax": max(f["outsideOwnBoxCm"] for f in CHK["files"].values()),
                  "cornerTrimMaxCm": trim, "polygonNonPlanarityMaxCm": npl, "protectedLabels": CHK["labels"], "coplanarAddedPairs": [k for k, v in CHK["coplanar"].items() if v["addedMm2"] > 0.01]},
       "contacts": {n: [{"with": r["name"], "kind": r["kind"]} for r in rr] for n, rr in CHK["contacts"].items()}, "lodContacts": CHK["lodContacts"],
       "inheritedCoplanar": CHK["coplanar"]}
json.dump(MAN, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def kind_zh(k):
    for a, z in (("embedded/intersecting", "嵌入/相交"), ("face-on-face contact", "面贴面接触"), ("touching (<= 0.001 cm)", "贴合 ≤0.001 cm"), ("(inside the 0.05 cm export tolerance, NOT a seat)", "（在 0.05 cm 导出容差内，不算承托）"),
                 ("gap ", "间隙 "), (" (as before)", "（同原件）"), (" (was: ", "（原："), ("cm)", "cm）")): k = k.replace(a, z)
    return k
F0 = {p: CHK["files"][BLD["parts"][p]["lods"]["LOD0"]["name"]] for p in ids}
def contact_line(p):
    rr = CHK["contacts"][BLD["parts"][p]["lods"]["LOD0"]["name"]]; emb = [r for r in rr if r["kind"].startswith("embedded")]; other = [r for r in rr if not r["kind"].startswith("embedded")]
    s = "嵌入 %d 件（全部同原件）" % len(emb) if all("as before" in r["kind"] for r in emb) else "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in emb)
    return s + ("；" + "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in other) if other else "")
lc = CHK["lodContacts"]; lost = [(n, r) for n, rr in sorted(lc.items()) for r in rr if not r["kept"]]
FILL = {"MAPPING": "\n".join("| %s | %s %s | %s | %s | %d | %s |" % (REF[p]["sourceId"], p, REF[p]["name"], BLD["parts"][p]["role"], REF[p]["slots"][0], REF[p]["triangles"],
                             " / ".join(str(BLD["parts"][p]["lods"]["LOD%d" % l]["triangles"]) for l in range(3))) for p in ids),
        "PIVOT": "%d/%d 顶点差 ≤ %.1e cm，Lcl 一致" % (len(ids), len(ids), max(PIV["parts"][p]["maxVertexDiffCm"] for p in ids)),
        "BOX": "%.4f" % MAN["checks"]["outsideOwnBoxCmMax"], "TRIM": "回压 0，三角化前最大多边形不共面 %.6f cm（浮点噪声）" % npl,
        "CONTACTS": "\n".join("  - %s %s：%s" % (BLD["parts"][p]["role"], REF[p]["name"], contact_line(p)) for p in ids),
        "LODCONTACT": ("  - LOD1/LOD2 共复测 %d 对，全部保持接触" % sum(len(rr) for rr in lc.values())) if not lost else "\n".join("  - %s ~ %s：%s（LOD0 为 %s）" % (n.replace("SM_D03_", ""), r["with"], kind_zh(r["kind"]), kind_zh(r["lod0"])) for n, r in lost),
        "LABELS": "\n".join("  - %s：LOD0/1/2 最大距离变化 %s cm，49 条射线全部命中" % (k, " / ".join("%.0e" % r["maxDistanceChangeCm"] for r in v)) for k, v in CHK["labels"].items()),
        "DENS": "；".join("%s %.1f" % (k, v) for k, v in CHK["uvAtlas"]["seenDensityMedianPxPerCmByRole"].items()), "COVER": "%.1f%%" % (100 * CHK["uvAtlas"]["coveredFraction"]),
        "TRIS": " / ".join(str(CHK["triangles"]["byLod"][str(l)]) for l in range(3)), "ORIGTRIS": str(CHK["triangles"]["original"]),
        "BLENDSHA": SH["blend/D03_Workbay_%s.blend" % TAG], "TEXSHA": "；".join("%s `%s`" % (k.replace("textures/", ""), v) for k, v in SH.items() if k.startswith("textures/")),
        "LODTEX": "\n".join("  - %s：缩色 %.1f%%" % (n.replace("SM_D03_", ""), 100 * f["lodTexelRatio"]["areaShareShrunk"]) for n, f in sorted(CHK["files"].items()) if f["lod"] > 0 and f["lodTexelRatio"]["areaShareShrunk"] >= 0.05) or "  - 无（全部 < 5 %）",
        "LODDEV": "；".join("%s %.2f" % (n.replace("SM_D03_", ""), f["maxDeviationFromLOD0Cm"]) for n, f in sorted(CHK["files"].items()) if f["lod"] == 2 and f["maxDeviationFromLOD0Cm"] >= 0.3) or "全部 < 0.3 cm"}
txt = open(os.path.join(KIT, "work", "README-%s.md" % TAG.lower()), encoding="utf-8").read()
for k, v in FILL.items(): txt = txt.replace("@@%s@@" % k, v)
if "@@" in txt: raise SystemExit("README placeholder left: " + txt[txt.index("@@"):txt.index("@@") + 20])
open(os.path.join(ST, "README.md"), "w", encoding="utf-8", newline="\n").write(txt)
files = sorted(os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/") for dp, _, fs in os.walk(ST) for f in fs)
with open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s\t%d\n" % (r, os.path.getsize(os.path.join(ST, r))))
files = sorted(files + ["FILELIST.txt"])
with open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s  %s\n" % (sha(os.path.join(ST, r)), r))
print("D03_PACKAGE_OK", TAG, len(files) + 1, "files", sha(os.path.join(ST, "SHA256SUMS.txt")))

# ART-FUT-DETAIL-03 (Claude): freeze one textured candidate batch staging-<p2|p3|p4> (P1 sample not yet engine-accepted: candidate, not an
# installation approval). P2 reuses atlas WorkbayA (byte copies of staging-p1/textures, mirrored UVs, uv-mirror-report); P3 / P4 share
# atlas WorkbayB (composed from their two bakes, atlas-proof, own bake half kept). Refuses an existing staging dir and any failed
# precondition: d03_check pass, pivot control pass, no pressed-back vertex, non-planarity <= 1e-4 cm, a complete render log, the atlas
# proof (P3 / P4) or the texture identity with staging-p1 (P2). Nothing goes to Unreal / Unity / saves.
# Usage: python package_d03_final.py <kit dir> <work run dir> <Starship-Unreal-Lab dir> <fbx_raw dir> <group> <TAG>
import sys, os, json, shutil, hashlib, glob, csv
KIT, RUN, LAB, FBXRAW, GROUP, TAG = sys.argv[1:7]; tl = TAG.lower()
sys.path.insert(0, os.path.join(KIT, "source")); sys.dont_write_bytecode = True
from d03_groups import GROUPS
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for x in iter(lambda: f.read(1 << 20), b""): h.update(x)
    return h.hexdigest()
AT = GROUPS[GROUP]["ATLAS"]; TN = "T_D03_Workbay" + AT
CONP = os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"); CON = json.load(open(CONP, encoding="utf-8")); REF = {p["id"]: p for p in CON["referenceParts"]}
CHK = json.load(open(os.path.join(RUN, "d03-check.json"), encoding="utf-8")); BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))
PIV = json.load(open(os.path.join(RUN, "pivot-" + TAG, "pivot-control.json"), encoding="utf-8")); RL = json.load(open(os.path.join(RUN, "render", "render-log.json"), encoding="utf-8"))
ids = CON["groups"][GROUP]; P1ST = os.path.join(KIT, "staging-p1")
trim = max(t["maxCm"] for p in BLD["parts"].values() for t in p["cornerTrim"].values()); npl = max(v for p in BLD["parts"].values() for v in p["maxPolygonNonPlanarityCm"].values())
pngs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(RUN, "render", "*.png"))); texs = sorted(glob.glob(os.path.join(RUN, "final", "textures", "*.png")))
if TAG == "P2":
    MIR = json.load(open(os.path.join(RUN, "final", "data", "uv-mirror-report.json"), encoding="utf-8")); BAK = json.load(open(os.path.join(P1ST, "data", "bake-report.json"), encoding="utf-8"))
    texok = all(sha(t) == sha(os.path.join(P1ST, "textures", os.path.basename(t))) for t in texs) and len(texs) == 3; MATSLOT = "MI_D03_WorkbayA_P2"
else:
    PRO = json.load(open(os.path.join(RUN, "final", "data", "atlas-proof.json"), encoding="utf-8")); BAK = json.load(open(os.path.join(RUN, "final", "data", "bake-report.json"), encoding="utf-8"))
    texok = PRO["pass"] and len(texs) == 3; MATSLOT = "MI_D03_WorkbayB"
if not (CHK["pass"] and PIV["pass"] and trim == 0 and npl <= 1e-4 and sorted(r["file"] for r in RL["renders"]) == pngs and texok):
    raise SystemExit("precondition failed: check %s pivot %s trim %s nonplanar %s renders %d/%d textures %s" % (CHK["pass"], PIV["pass"], trim, npl, len(RL["renders"]), len(pngs), texok))
ST = os.path.join(KIT, "staging-" + tl)
if os.path.exists(ST): raise SystemExit("%s exists already: frozen, not touched" % ST)
os.makedirs(ST)
def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); return rel
cp(os.path.join(RUN, "final", "blend", "D03_Workbay_%s.blend" % TAG), "blend/D03_Workbay_%s.blend" % TAG)
for t in texs: cp(t, "textures/" + os.path.basename(t))
names = {BLD["parts"][p]["lods"]["LOD%d" % l]["name"] for p in ids for l in range(3)}
for n in sorted(names): cp(os.path.join(RUN, "fbx", n + ".fbx"), "fbx/%s.fbx" % n)
for src, rel in ((os.path.join(RUN, "data", "build-report.json"), "data/build-report.json"), (os.path.join(RUN, "d03-check.json"), "data/d03-check.json"),
                 (os.path.join(RUN, "pivot-" + TAG, "pivot-control.json"), "data/pivot-control.json"), (os.path.join(KIT, "work", "out", "inv", "%s-inventory.json" % tl), "data/%s-inventory.json" % tl)): cp(src, rel)
if TAG == "P2": cp(os.path.join(RUN, "final", "data", "uv-mirror-report.json"), "data/uv-mirror-report.json"); cp(os.path.join(P1ST, "data", "bake-report.json"), "data/bake-report-atlasA-staging-p1.json")
else:
    cp(os.path.join(RUN, "final", "data", "bake-report.json"), "data/bake-report.json"); cp(os.path.join(RUN, "final", "data", "atlas-proof.json"), "data/atlas-proof.json")
    for f in sorted(glob.glob(os.path.join(RUN, "final", "bakehalf", "*.png"))): cp(f, "data/bakehalf-%s/%s" % (tl, os.path.basename(f)))
for f in pngs + ["render-log.json"]: cp(os.path.join(RUN, "render", f), "previews/renders/" + f)
for f in sorted(glob.glob(os.path.join(RUN, "boards", "*"))): cp(f, "previews/boards/" + os.path.basename(f))
SRCS = ["d03_geom.py", "d03_groups.py", "d03_inventory.py", "d03_build.py", "d03_check.py", "d03_pivot_control.py", "d03_render.py", "d03_compose.py", "package_d03_final.py"]
SRCS += ["d03_mirror_uv.py"] if TAG == "P2" else ["d03_bake.py", "d03_atlas_compose.py"]
for f in SRCS: cp(os.path.join(KIT, "source", f), "source/" + f)
cp(os.path.join(FBXRAW, "fbx_raw.py"), "source/fbx_raw.py")
rows = []
for p in ids:
    for l in range(3):
        n = BLD["parts"][p]["lods"]["LOD%d" % l]["name"]; f = CHK["files"][n]
        rows.append({"sourceId": REF[p]["sourceId"], "partId": p, "sourceName": REF[p]["name"], "role": BLD["parts"][p]["role"], "lod": l, "fbx": "fbx/%s.fbx" % n, "triangles": f["triangles"],
                     "originalTriangles": REF[p]["triangles"], "materialSlot": MATSLOT, "originalSlot": REF[p]["slots"][0], "originUeCm": REF[p]["origin"], "lclRotation": f["lcl"]["Lcl Rotation"]})
with open(os.path.join(ST, "data", "%s-mapping.csv" % tl), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); [w.writerow(r) for r in rows]
SH = {rel: sha(os.path.join(ST, rel)) for rel in ["blend/D03_Workbay_%s.blend" % TAG] + ["textures/" + os.path.basename(t) for t in texs]}
MAN = {"request": "ART-FUT-DETAIL-03 workbay / cargo equipment, %s %s textured CANDIDATE (%d parts)" % (TAG, GROUP, len(ids)), "author": "Claude", "date": "2026-10-28", "kind": "candidate",
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-cargo-equipment.json", "sha256": sha(CONP)},
       "status": "textured candidate for Codex acceptance; the P1 sample is not engine-accepted yet, so this is not an installation approval; nothing written into Unreal, Unity, older packages or saves",
       "greybox": False, "unrealVerified": False, "gpuVerified": False, "installed": False, "mapping": rows,
       "triangles": {"byLod": CHK["triangles"]["byLod"], "original": CHK["triangles"]["original"], "suiteBudget": CON["budgets"]},
       "material": {"slot": MATSLOT, "slotsPerPart": 1, "twoSided": False, "blendMode": "opaque", "culling": "back faces culled (one-sided)", "originalSharedMaterialsChanged": False},
       "atlas": {"name": "Workbay" + AT, "resolution": 2048, "sha256": {k: v for k, v in SH.items() if k.startswith("textures/")}, "uvRegion": GROUPS[GROUP]["UVREG"]},
       "textures": {"textures/%s_BaseColor.png" % TN: "sRGB", "textures/%s_Normal.png" % TN: "linear, tangent space, DirectX (green down)", "textures/%s_ORM.png" % TN: "linear, R AO / G roughness / B metallic"},
       "editableBlend": {"path": "blend/D03_Workbay_%s.blend" % TAG, "sha256": SH["blend/D03_Workbay_%s.blend" % TAG]}, "zones": BAK["zones"],
       "checks": {"pass": CHK["pass"], "uvAtlas": CHK["uvAtlas"], "pivotControl": PIV["pass"], "outsideOwnBoxCmMax": max(f["outsideOwnBoxCm"] for f in CHK["files"].values()), "cornerTrimMaxCm": trim,
                  "polygonNonPlanarityMaxCm": npl, "protectedLabels": CHK["labels"], "coplanarAddedPairs": [k for k, v in CHK["coplanar"].items() if v["addedMm2"] > 0.01]},
       "contacts": {n: [{"with": r["name"], "kind": r["kind"]} for r in rr] for n, rr in CHK["contacts"].items()}, "lodContacts": CHK["lodContacts"]}
if TAG == "P2": MAN["textureReuse"] = {"from": "staging-p1/textures", "byteIdentical": True, "meshes": "exact mirror of the staging-p1 LOD meshes (triangulation and UVs corner by corner)",
                                      "maxDistanceToP2BuildCm": MIR["maxDistanceToP2BuildCm"],
                                      "aoNote": "atlas A AO was baked in the P1 surroundings (pump in front); recommended: MI_D03_WorkbayA_P2 with the ORM.R AO contribution off"}
else: MAN["atlasProof"] = {"pass": PRO["pass"], "split": PRO["split"], "maps": PRO["maps"]}
SLAT = {n: f["maxDeviationFromLOD0Cm"] for n, f in CHK["files"].items() if "GrilleSlat" in n and f["lod"] == 2}
if SLAT: MAN["knownLimitations"] = {"grilleSlatLod2Ends": {"maxDeviationFromLOD0Cm": SLAT, "comparison": ["previews/renders/beauty_grille_close_LOD0.png"] + ["previews/renders/beauty_walk_cargo_far_LOD%d.png" % l for l in range(3)],
                                                          "decision": "kept with evidence (MAIN210); refine only if the engine view-distance review shows it in normal use"}}
json.dump(MAN, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def kind_zh(k):
    for a, z in (("embedded/intersecting", "嵌入/相交"), ("face-on-face contact", "面贴面接触"), ("touching (<= 0.001 cm)", "贴合 ≤0.001 cm"), ("(inside the 0.05 cm export tolerance, NOT a seat)", "（在 0.05 cm 导出容差内，不算承托）"),
                 ("gap ", "间隙 "), (" (as before)", "（同原件）"), (" (was: ", "（原："), ("cm)", "cm）")): k = k.replace(a, z)
    return k
def contact_line(p):
    rr = CHK["contacts"][BLD["parts"][p]["lods"]["LOD0"]["name"]]; emb = [r for r in rr if r["kind"].startswith("embedded")]; other = [r for r in rr if not r["kind"].startswith("embedded")]
    s = ("嵌入 %d 件（全部同原件）" % len(emb) if all("as before" in r["kind"] for r in emb) else "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in emb)) if emb else "无嵌入"
    return s + ("；" + "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in other) if other else "")
txt = open(os.path.join(KIT, "work", "README-final-%s.md" % tl), encoding="utf-8").read()   # per-batch design / material / limit text
DES, MATT, LIM, EXT = (txt.split("\n@@@\n") + ["", "", "", ""])[:4]
lc = CHK["lodContacts"]; lost = [(n, r) for n, rr in sorted(lc.items()) for r in rr if not r["kept"]]
FILL = {"GROUPNAME": {"P2": "右侧维修机柜", "P3": "后部诊断与工具固定", "P4": "货舱冷链外壳与上部管夹"}[TAG], "TAG": TAG, "TAGL": tl, "COUNT": str(len(ids)), "MATSLOT": MATSLOT,
        "BLENDSHA": SH["blend/D03_Workbay_%s.blend" % TAG], "TEXSHA": "；".join("%s `%s`" % (k.replace("textures/", ""), v) for k, v in SH.items() if k.startswith("textures/")),
        "DESIGN": DES.strip(), "MATERIAL": MATT.strip().replace("@@MIRRORMAX@@", "%.1e" % MIR["maxDistanceToP2BuildCm"] if TAG == "P2" else ""), "LIMITS": LIM.strip(), "EXTRA": ("\n" + EXT.strip() + "\n") if EXT.strip() else "",
        "STEPS": "d03_inventory → d03_build → d03_mirror_uv → d03_check → d03_pivot_control → d03_render → d03_compose → package_d03_final" if TAG == "P2" else
                 "d03_inventory → d03_build（P3、P4 各一次）→ d03_check → d03_bake（P3、P4 各一次）→ d03_atlas_compose → d03_pivot_control → d03_render → d03_compose → package_d03_final",
        "MAPPING": "\n".join("| %s | %s %s | %s | %s | %d | %s |" % (REF[p]["sourceId"], p, REF[p]["name"], BLD["parts"][p]["role"], REF[p]["slots"][0], REF[p]["triangles"],
                             " / ".join(str(BLD["parts"][p]["lods"]["LOD%d" % l]["triangles"]) for l in range(3))) for p in ids),
        "TRIS": " / ".join(str(CHK["triangles"]["byLod"][str(l)]) for l in range(3)), "ORIGTRIS": str(CHK["triangles"]["original"]),
        "PIVOT": "%d/%d 顶点差 ≤ %.1e cm，Lcl 一致" % (len(ids), len(ids), max(PIV["parts"][p]["maxVertexDiffCm"] for p in ids)),
        "BOX": "%.4f" % MAN["checks"]["outsideOwnBoxCmMax"], "TRIM": "回压 0，三角化前最大多边形不共面 %.6f cm（浮点噪声）" % npl,
        "CONTACTS": "\n".join("    - %s %s：%s" % (BLD["parts"][p]["role"], REF[p]["name"], contact_line(p)) for p in ids),
        "LODCONTACT": ("  - LOD1/LOD2 共复测 %d 对，全部保持接触" % sum(len(rr) for rr in lc.values())) if not lost else "\n".join("  - %s ~ %s：%s（LOD0 为 %s）" % (n.replace("SM_D03_", ""), r["with"], kind_zh(r["kind"]), kind_zh(r["lod0"])) for n, r in lost),
        "LABELS": "\n".join("  - %s：LOD0/1/2 最大距离变化 %s cm，49 条射线全部命中" % (k, " / ".join("%.0e" % r["maxDistanceChangeCm"] for r in v)) for k, v in CHK["labels"].items()) or "  - 本组附近没有受保护源标签",
        "DENS": "；".join("%s %.1f" % (k, v) for k, v in CHK["uvAtlas"]["seenDensityMedianPxPerCmByRole"].items()),
        "LODTEX": "\n".join("  - %s：缩色 %.1f%%" % (n.replace("SM_D03_", ""), 100 * f["lodTexelRatio"]["areaShareShrunk"]) for n, f in sorted(CHK["files"].items()) if f["lod"] > 0 and f["lodTexelRatio"]["areaShareShrunk"] >= 0.05) or "  - 无（全部 < 5 %）",
        "LODDEV": "；".join("%s %.2f" % (n.replace("SM_D03_", ""), f["maxDeviationFromLOD0Cm"]) for n, f in sorted(CHK["files"].items()) if f["lod"] == 2 and f["maxDeviationFromLOD0Cm"] >= 0.3) or "全部 < 0.3 cm"}
out = open(os.path.join(KIT, "work", "README-final.md"), encoding="utf-8").read()
for k, v in FILL.items(): out = out.replace("@@%s@@" % k, v)
if "@@" in out: shutil.rmtree(ST); raise SystemExit("README placeholder left: " + out[out.index("@@"):out.index("@@") + 20])
open(os.path.join(ST, "README.md"), "w", encoding="utf-8", newline="\n").write(out)
files = sorted(os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/") for dp, _, fs in os.walk(ST) for f in fs)
with open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s\t%d\n" % (r, os.path.getsize(os.path.join(ST, r))))
files = sorted(files + ["FILELIST.txt"])
with open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s  %s\n" % (sha(os.path.join(ST, r)), r))
print("D03_FINAL_PACKAGE_OK", TAG, len(files) + 1, "files", sha(os.path.join(ST, "SHA256SUMS.txt")))

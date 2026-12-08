# ART-FUT-DETAIL-02 P3 / P4 (Claude): assemble the two frozen batches staging-p3 (16 control-module parts) and staging-p4 (3 insert pads)
# from one work run. Both carry the same editable .blend and the same atlas B (byte-identical copies, hashes listed in both manifests);
# each carries its own FBX, mapping, pivot control and README. Refuses existing staging dirs and any failed precondition: p34_check pass,
# both pivot controls pass, no pressed-back vertex, polygon non-planarity <= 1e-4 cm (float noise). Nothing goes to Unreal / Unity / saves.
# Usage: python package_p34.py <kit dir> <work run dir> <Starship-Unreal-Lab dir> <fbx_raw dir>
import sys, os, json, shutil, hashlib, glob, csv
KIT, RUN, LAB, FBXRAW = sys.argv[1:5]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for x in iter(lambda: f.read(1 << 20), b""): h.update(x)
    return h.hexdigest()
CONP = os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"); ADDP = os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-p34-addendum.json")
CON, ADD = json.load(open(CONP, encoding="utf-8")), json.load(open(ADDP, encoding="utf-8")); REF = {p["id"]: p for p in CON["referenceParts"] + CON["protectedParts"]}
CHK = json.load(open(os.path.join(RUN, "p34-check.json"), encoding="utf-8")); BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))
BAK = json.load(open(os.path.join(RUN, "final", "data", "bake-report.json"), encoding="utf-8"))
PIV = {b: json.load(open(os.path.join(RUN, "pivot-%s" % g, "pivot-control.json"), encoding="utf-8")) for b, g in (("P3", "P3_control_modules"), ("P4", "P4_insert_and_connection_surfaces"))}
trim = max(t["maxCm"] for p in BLD["parts"].values() for t in p["cornerTrim"].values()); npl = max(v for p in BLD["parts"].values() for v in p["maxPolygonNonPlanarityCm"].values())
if not (CHK["pass"] and PIV["P3"]["pass"] and PIV["P4"]["pass"] and trim == 0 and npl <= 1e-4): raise SystemExit("precondition failed: check %s pivots %s/%s trim %s nonplanar %s" % (CHK["pass"], PIV["P3"]["pass"], PIV["P4"]["pass"], trim, npl))
BATCH = {"P3": ADD["scope"]["P3ReplacementParts"], "P4": ADD["scope"]["P4ReplacementParts"]}
if any(not PIV[b]["parts"].get(p, {}).get("lclSame") for b, ids in BATCH.items() for p in ids): raise SystemExit("precondition failed: a part of the addendum scope has no passing pivot control")
for b in BATCH:
    if os.path.exists(os.path.join(KIT, "staging-" + b.lower())): raise SystemExit("staging-%s exists already: frozen, not touched" % b.lower())
SHARED = {"blend/K01_CockpitEquipment_P34.blend": os.path.join(RUN, "final", "blend", "K01_CockpitEquipment_P34.blend")}
for f in glob.glob(os.path.join(RUN, "final", "textures", "*.png")): SHARED["textures/" + os.path.basename(f)] = f
SHARED_SHA = {k: sha(v) for k, v in SHARED.items()}
def kind_zh(k):
    for a, z in (("embedded/intersecting", "嵌入/相交"), ("face-on-face contact", "面贴面接触"), ("touching (<= 0.001 cm)", "贴合 ≤0.001 cm"), ("(inside the 0.05 cm export tolerance, NOT a seat)", "（在 0.05 cm 导出容差内，不算承托）"),
                 ("gap ", "间隙 "), (" (as before)", "（同原件）"), (" (was: ", "（原："), ("cm)", "cm）")): k = k.replace(a, z)
    return k
for b, ids in BATCH.items():
    lb = b.lower(); ST = os.path.join(KIT, "staging-" + lb); os.makedirs(ST)
    def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); return rel
    for rel, src in SHARED.items(): cp(src, rel)
    names = {BLD["parts"][p]["lods"]["LOD%d" % l]["name"] for p in ids for l in range(3)}
    for n in sorted(names): cp(os.path.join(RUN, "fbx", n + ".fbx"), "fbx/%s.fbx" % n)
    for src, rel in ((os.path.join(RUN, "data", "build-report.json"), "data/build-report.json"), (os.path.join(RUN, "final", "data", "bake-report.json"), "data/bake-report.json"),
                     (os.path.join(RUN, "p34-check.json"), "data/p34-check.json"), (os.path.join(RUN, "pivot-%s" % {"P3": "P3_control_modules", "P4": "P4_insert_and_connection_surfaces"}[b], "pivot-control.json"), "data/pivot-control.json"),
                     (os.path.join(KIT, "work", "out", "p34", "p34-inventory.json"), "data/p34-inventory.json")): cp(src, rel)
    for f in sorted(glob.glob(os.path.join(RUN, "render", "*.png"))) + [os.path.join(RUN, "render", "render-log.json")]: cp(f, "previews/renders/" + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(RUN, "boards", "*"))): cp(f, "previews/boards/" + os.path.basename(f))
    for f in ("p34_inventory.py", "p34_survey_render.py", "p34_build.py", "p34_check.py", "p34_bake.py", "shell_pivot_control.py", "p34_render.py", "p34_compose.py", "package_p34.py"): cp(os.path.join(KIT, "source", f), "source/" + f)
    cp(os.path.join(FBXRAW, "fbx_raw.py"), "source/fbx_raw.py")
    rows = []
    for p in ids:
        for l in range(3):
            n = BLD["parts"][p]["lods"]["LOD%d" % l]["name"]; f = CHK["files"][n]
            rows.append({"sourceId": REF[p]["sourceId"], "partId": p, "sourceName": REF[p]["name"], "role": BLD["parts"][p]["role"], "lod": l, "fbx": "fbx/%s.fbx" % n, "triangles": f["triangles"],
                         "originalTriangles": REF[p]["triangles"], "materialSlot": "MI_K01_EquipB", "originUeCm": REF[p]["origin"], "lclRotation": f["lcl"]["Lcl Rotation"]})
    with open(os.path.join(ST, "data", "%s-mapping.csv" % lb), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); [w.writerow(r) for r in rows]
    files0 = {n: CHK["files"][n] for n in names}
    MAN = {"request": "ART-FUT-DETAIL-02 Kestrel K-01 cockpit equipment refinement, batch %s (%d parts; MAIN204 addendum scope)" % (b, len(ids)), "author": "Claude", "date": "2026-10-27",
           "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json", "sha256": sha(CONP)},
           "addendum": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-02-p34-addendum.json", "sha256": sha(ADDP)},
           "status": "staged for Codex acceptance; nothing written into Unreal, Unity, older packages or saves", "engineTested": False, "gpuVerified": False,
           "renders": "Blender Cycles CPU review pictures (same camera, same exposure); not Unreal and not GPU passes",
           "retainedOriginalParts": ADD["scope"]["retainedOriginalParts"] if b == "P3" else [], "mapping": rows,
           "triangles": {"thisBatchByLod": {str(l): sum(r["triangles"] for r in rows if r["lod"] == l) for l in range(3)}, "p3p4": CHK["triangles"]},
           "material": {"slot": "MI_K01_EquipB", "twoSided": False, "blendMode": "opaque", "culling": "back faces culled (one-sided)", "originalSharedMaterialsChanged": False,
                        "note": "candidate material only; mat_0017 (two-sided) and every other original shared material untouched"},
           "atlas": {"name": "B", "shared": "staging-p3 and staging-p4 carry byte-identical copies", "sha256": {k: v for k, v in SHARED_SHA.items() if k.startswith("textures/")}},
           "sharedFiles": SHARED_SHA,
           "textures": {"textures/T_K01_EquipB_BaseColor.png": "sRGB", "textures/T_K01_EquipB_Normal.png": "linear, tangent space, DirectX (green down)", "textures/T_K01_EquipB_ORM.png": "linear, R AO / G roughness / B metallic"},
           "zones": BAK["zones"],
           "checks": {"pass": CHK["pass"], "uvAtlasB": CHK["uvAtlasB"], "coplanarAddedPairs": [k for k, v in CHK["coplanar"].items() if v["addedMm2"] > 0.01], "pivotControl": PIV[b]["pass"],
                      "outsideOwnBoxCmMax": max(f["outsideOwnBoxCm"] for f in files0.values()), "cornerTrimMaxCm": trim, "polygonNonPlanarityMaxCm": npl},
           "contacts": {n: [{"with": r["name"], "kind": r["kind"], **({"authorised": r["authorised"]} if "authorised" in r else {})} for r in rr] for n, rr in CHK["contacts"].items() if n in names},
           "lodContacts": {n: rr for n, rr in CHK["lodContacts"].items() if n in names},
           "throttleBars": CHK["throttleBars"] if b == "P3" else None, "inherited coplanar": {k: v for k, v in CHK["coplanar"].items() if any(n in k for n in names)}}
    json.dump(MAN, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    F0 = {p: CHK["files"][BLD["parts"][p]["lods"]["LOD0"]["name"]] for p in ids}
    FILL = {"MAPPING": "\n".join("| %s | %s %s | %s | %d | %s |" % (REF[p]["sourceId"], p, REF[p]["name"], BLD["parts"][p]["role"], REF[p]["triangles"],
                                 " / ".join(str(BLD["parts"][p]["lods"]["LOD%d" % l]["triangles"]) for l in range(3))) for p in ids),
            "PIVOT": "%d/%d 顶点差 ≤ %.1e cm，Lcl 一致" % (len(ids), len(ids), max(PIV[b]["parts"][p]["maxVertexDiffCm"] for p in ids)) + ("（对照组按基础契约含三片沿用的隐藏环，同样通过）" if len(PIV[b]["parts"]) > len(ids) else ""),
            "BOX": "%.4f" % MAN["checks"]["outsideOwnBoxCmMax"], "TRIM": "回压 0，三角化前最大多边形不共面 %.6f cm（浮点噪声）" % npl,
            "CONTACTS": "\n".join("  - %s：%s" % (BLD["parts"][p]["role"], "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in CHK["contacts"][BLD["parts"][p]["lods"]["LOD0"]["name"]]) or "无邻接") for p in ids),
            "DENS": "%.1f" % CHK["uvAtlasB"]["seenDensityMedianPxPerCm_" + b], "TRIS": " / ".join(MAN["triangles"]["thisBatchByLod"][str(l)].__str__() for l in range(3)),
            "BLENDSHA": SHARED_SHA["blend/K01_CockpitEquipment_P34.blend"], "TEXSHA": "；".join("%s `%s`" % (k.replace("textures/", ""), v) for k, v in SHARED_SHA.items() if k.startswith("textures/")),
            "LODTEX": "\n".join("  - %s：缩色 %.1f%%" % (n.replace("SM_K01_", ""), 100 * f["lodTexelRatio"]["areaShareShrunk"]) for n, f in sorted(files0.items()) if f["lod"] > 0 and f["lodTexelRatio"]["areaShareShrunk"] >= 0.05) or "  - 无（全部 < 5 %）"}
    lc = {n: rr for n, rr in CHK["lodContacts"].items() if n in names}; lost = [(n, r) for n, rr in sorted(lc.items()) for r in rr if not r["kept"]]
    FILL["LODCONTACT"] = ("  - LOD1/LOD2 共复测 %d 对，全部保持接触" % sum(len(rr) for rr in lc.values())) if not lost else "\n".join(
        "  - %s ~ %s：%s（LOD0 为 %s）" % (n.replace("SM_K01_", ""), r["with"], kind_zh(r["kind"]), kind_zh(r["lod0"])) for n, r in lost)
    if b == "P3":
        tb = CHK["throttleBars"]; FILL["BARS"] = "\n".join("  - %s：%s" % (l, "；".join("%s 间隙 %.2e cm、承托 %.1f mm²" % (r["name"], r["signedGapCm"], r["seatedOnHeadTopMm2"]) for r in c["bars"])) for l, c in tb["candidate"].items())
        FILL["BARS0"] = "；".join("%s 间隙 %.2e cm、承托 %.1f mm²" % (r["name"], r["signedGapCm"], r["seatedOnHeadTopMm2"]) for r in tb["original"]["bars"])
    txt = open(os.path.join(KIT, "work", "README-%s.md" % lb), encoding="utf-8").read()
    for k, v in FILL.items(): txt = txt.replace("@@%s@@" % k, v)
    if "@@" in txt: raise SystemExit("README placeholder left: " + txt[txt.index("@@"):txt.index("@@") + 20])
    open(os.path.join(ST, "README.md"), "w", encoding="utf-8", newline="\n").write(txt)
    files = sorted(os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/") for dp, _, fs in os.walk(ST) for f in fs)
    with open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
        for r in files: fh.write("%s\t%d\n" % (r, os.path.getsize(os.path.join(ST, r))))
    files = sorted(files + ["FILELIST.txt"])
    with open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
        for r in files: fh.write("%s  %s\n" % (sha(os.path.join(ST, r)), r))
    print("P34_PACKAGE_OK", b, len(files) + 1, "files", sha(os.path.join(ST, "SHA256SUMS.txt")))

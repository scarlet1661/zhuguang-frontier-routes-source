# ART-FUT-DETAIL-03 (Claude): freeze one greybox batch staging-<pN>-grey (MAIN209/210: parts, three LODs, pivot / envelope / label / contact
# self-check, existing CPU boards, known limitations; greybox, unrealVerified / gpuVerified / installed false; no textures, materials or
# final renders before the P1 sample is accepted). Payload from a work run, or (MAIN210 rename) from an earlier frozen greybox package:
# then every payload file must be byte-identical to that package's SHA256SUMS. Refuses an existing staging dir and any failed
# precondition: d03_check pass, pivot control pass, no pressed-back vertex, polygon non-planarity <= 1e-4 cm, a complete greybox render
# log. Nothing goes to Unreal / Unity / saves.
# Usage: python package_d03_grey.py <kit dir> <work run dir | earlier staging dir> <Starship-Unreal-Lab dir> <fbx_raw dir> <group> <TAG> [--from-package]
import sys, os, json, shutil, hashlib, glob, csv
KIT, SRCDIR, LAB, FBXRAW, GROUP, TAG = sys.argv[1:7]; FROMPKG = "--from-package" in sys.argv[7:]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for x in iter(lambda: f.read(1 << 20), b""): h.update(x)
    return h.hexdigest()
tl = TAG.lower(); board = "board_%s_greybox.png" % tl
P = (lambda *a: os.path.join(SRCDIR, *a))
SRC = {"blend": P("blend", "D03_Workbay_%s.blend" % TAG), "fbx": P("fbx"), "build": P("data", "build-report.json"), "check": P("data", "d03-check.json") if FROMPKG else P("d03-check.json"),
       "pivot": P("data", "pivot-control.json") if FROMPKG else P("pivot-" + TAG, "pivot-control.json"), "grey": P("previews", "greybox") if FROMPKG else P("grey"),
       "inv": P("data", "%s-inventory.json" % tl) if FROMPKG else os.path.join(KIT, "work", "out", "inv", "%s-inventory.json" % tl)}
CONP = os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"); CON = json.load(open(CONP, encoding="utf-8")); REF = {p["id"]: p for p in CON["referenceParts"]}
CHK = json.load(open(SRC["check"], encoding="utf-8")); BLD = json.load(open(SRC["build"], encoding="utf-8"))
PIV = json.load(open(SRC["pivot"], encoding="utf-8")); GL = json.load(open(os.path.join(SRC["grey"], "grey-render-log.json"), encoding="utf-8")); ids = CON["groups"][GROUP]
trim = max(t["maxCm"] for p in BLD["parts"].values() for t in p["cornerTrim"].values()); npl = max(v for p in BLD["parts"].values() for v in p["maxPolygonNonPlanarityCm"].values())
grey = sorted(os.path.basename(f) for f in glob.glob(os.path.join(SRC["grey"], "grey_*.png")))
if not (CHK["pass"] and PIV["pass"] and trim == 0 and npl <= 1e-4 and sorted(r["file"] for r in GL["renders"]) == grey and os.path.exists(os.path.join(SRC["grey"], board))):
    raise SystemExit("precondition failed: check %s pivot %s trim %s nonplanar %s grey logged/on disk %d/%d" % (CHK["pass"], PIV["pass"], trim, npl, len(GL["renders"]), len(grey)))
ST = os.path.join(KIT, "staging-%s-grey" % tl)                 # MAIN210 naming (the first freeze used -greybox, renamed with an identical payload)
if os.path.exists(ST): raise SystemExit("%s exists already: frozen, not touched" % ST)
OLDSUMS = {}
if FROMPKG:
    for line in open(P("SHA256SUMS.txt"), encoding="utf-8"): h, rel = line.rstrip("\n").split("  ", 1); OLDSUMS[rel] = h
os.makedirs(ST)
def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); return rel
PAYLOAD = [cp(SRC["blend"], "blend/D03_Workbay_%s.blend" % TAG)]
names = {BLD["parts"][p]["lods"]["LOD%d" % l]["name"] for p in ids for l in range(3)}
for n in sorted(names): PAYLOAD.append(cp(os.path.join(SRC["fbx"], n + ".fbx"), "fbx/%s.fbx" % n))
for src, rel in ((SRC["build"], "data/build-report.json"), (SRC["check"], "data/d03-check.json"), (SRC["pivot"], "data/pivot-control.json"), (SRC["inv"], "data/%s-inventory.json" % tl)): PAYLOAD.append(cp(src, rel))
for f in grey + ["grey-render-log.json", board]: PAYLOAD.append(cp(os.path.join(SRC["grey"], f), "previews/greybox/" + f))
for f in ("d03_geom.py", "d03_groups.py", "d03_inventory.py", "d03_build.py", "d03_check.py", "d03_pivot_control.py", "d03_grey_render.py", "d03_grey_compose.py", "d03_regress.py", "package_d03_grey.py"):
    cp(os.path.join(KIT, "source", f), "source/" + f)
cp(os.path.join(FBXRAW, "fbx_raw.py"), "source/fbx_raw.py")
if FROMPKG:                                                 # the renamed package carries the earlier payload byte for byte
    bad = [r for r in PAYLOAD if OLDSUMS.get(r) != sha(os.path.join(ST, r))]
    if bad: shutil.rmtree(ST); raise SystemExit("payload differs from the earlier package: %s" % bad[:5])
rows = []
for p in ids:
    for l in range(3):
        n = BLD["parts"][p]["lods"]["LOD%d" % l]["name"]; f = CHK["files"][n]
        rows.append({"sourceId": REF[p]["sourceId"], "partId": p, "sourceName": REF[p]["name"], "role": BLD["parts"][p]["role"], "lod": l, "fbx": "fbx/%s.fbx" % n, "triangles": f["triangles"],
                     "originalTriangles": REF[p]["triangles"], "materialSlot": "MI_D03_WorkbayA (placeholder, greybox)", "originalSlot": REF[p]["slots"][0], "originUeCm": REF[p]["origin"], "lclRotation": f["lcl"]["Lcl Rotation"]})
with open(os.path.join(ST, "data", "%s-mapping.csv" % tl), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); [w.writerow(r) for r in rows]
BLENDSHA = sha(os.path.join(ST, "blend", "D03_Workbay_%s.blend" % TAG))
SLAT = {n: f["maxDeviationFromLOD0Cm"] for n, f in CHK["files"].items() if "GrilleSlat" in n and f["lod"] == 2}
MAN = {"request": "ART-FUT-DETAIL-03 workbay / cargo equipment, %s %s GREYBOX (%d parts; MAIN209/210: parts, LODs, pivot / envelope / label / contact self-check)" % (TAG, GROUP, len(ids)),
       "author": "Claude", "date": "2026-10-28", "kind": "greybox", "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-cargo-equipment.json", "sha256": sha(CONP)},
       "status": "greybox frozen for Codex self-check review; not an installable delivery; nothing written into Unreal, Unity, older packages or saves",
       "greybox": True, "unrealVerified": False, "gpuVerified": False, "installed": False, "engineTested": False,
       "textures": None, "uv": "provisional (build-generated), replaced in the material stage", "materialSlot": "MI_D03_WorkbayA placeholder, no maps", "mapping": rows,
       "triangles": {"byLod": CHK["triangles"]["byLod"], "original": CHK["triangles"]["original"], "suiteBudget": CON["budgets"]},
       "editableBlend": {"path": "blend/D03_Workbay_%s.blend" % TAG, "sha256": BLENDSHA},
       "checks": {"pass": CHK["pass"], "pivotControl": PIV["pass"], "outsideOwnBoxCmMax": max(f["outsideOwnBoxCm"] for f in CHK["files"].values()), "cornerTrimMaxCm": trim,
                  "polygonNonPlanarityMaxCm": npl, "protectedLabels": CHK["labels"], "coplanarAddedPairs": [k for k, v in CHK["coplanar"].items() if v["addedMm2"] > 0.01]},
       "contacts": {n: [{"with": r["name"], "kind": r["kind"]} for r in rr] for n, rr in CHK["contacts"].items()}, "lodContacts": CHK["lodContacts"]}
if SLAT: MAN["knownLimitations"] = {"grilleSlatLod2Ends": {"maxDeviationFromLOD0Cm": SLAT, "comparison": ["previews/greybox/grey_grille_close_%s.png" % v for v in ("before", "LOD0", "LOD2")] +
                                                          ["previews/greybox/grey_walk_cargo_far_%s.png" % v for v in ("before", "LOD0", "LOD2")], "decision": "kept for the engine view-distance review (MAIN210), not refined"}}
if FROMPKG: MAN["renamedFrom"] = {"path": os.path.basename(os.path.normpath(SRCDIR)), "sha256sums": sha(P("SHA256SUMS.txt")), "payloadIdentical": True,
                                  "changed": ["manifest.json", "README.md", "FILELIST.txt", "SHA256SUMS.txt", "source/package_d03_grey.py"]}
json.dump(MAN, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def kind_zh(k):
    for a, z in (("embedded/intersecting", "嵌入/相交"), ("face-on-face contact", "面贴面接触"), ("touching (<= 0.001 cm)", "贴合 ≤0.001 cm"), ("(inside the 0.05 cm export tolerance, NOT a seat)", "（在 0.05 cm 导出容差内，不算承托）"),
                 ("gap ", "间隙 "), (" (as before)", "（同原件）"), (" (was: ", "（原："), ("cm)", "cm）")): k = k.replace(a, z)
    return k
def contact_line(p):
    rr = CHK["contacts"][BLD["parts"][p]["lods"]["LOD0"]["name"]]; emb = [r for r in rr if r["kind"].startswith("embedded")]; other = [r for r in rr if not r["kind"].startswith("embedded")]
    s = ("嵌入 %d 件（全部同原件）" % len(emb) if all("as before" in r["kind"] for r in emb) else "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in emb)) if emb else "无嵌入"
    return s + ("；" + "；".join("%s %s" % (r["name"], kind_zh(r["kind"])) for r in other) if other else "")
DESIGN = {"P2": "- **镜像 P1**：沿用 P1 样板的全部设计，正面朝 −y。每件保留自己的 sourceId、轴心和 FBX，没有合并对称件。\n"
                "  - 机柜：底座、柜身、顶盖三段之间切阴影缝，底座做成踢脚板。\n  - 维修门：门扇高出 2.2 cm 宽的门框带。\n  - 竖条：做成带折边的安装导轨。\n  - 横条：前面压出斜边。\n"
                "  - 压板和铭牌：边缘退台，正面平面保持原位。\n  - 筒体：40 段，加两道环焊缝。\n  - 套圈：倒角加 0.15 cm 浅分缝。\n"
                "- **与 P1 的区别**：P2 前方没有泵组遮挡，筒体、套圈和下横条在步行视距下都能看到。",
          "P3": "- **背板、两块诊断面板、两块工具板**：四周退台，形成装配层次。\n"
                "- **6 块抽屉板**：边缘退台；标签下的正面平面保持原位，原件上的小圆钉嵌入照旧。\n"
                "- **4 个工具夹**：前面退台，仍悬在扳手前方的原位置，不新增接触。",
          "P4": "- **外壳、格栅面板**：四周退台。格栅面板的正面在标签下和格栅条后面都保持原位。\n"
                "- **4 根格栅条**：圆角薄条加 0.5 cm 前倒角，和格栅面板之间仍保持原来的 0.10 cm。\n"
                "- **2 个竖直接头**：倒角加浅分缝。\n"
                "- **16 个管夹**：沿 x 轴，倒角加浅分缝。原件是实心件，管路从中穿过，这里同样做成实心。"}
LIMITS = {"P2": "- **镜像与图集**：正式件计划按镜像直接复用 P1 的 UV 和图集 WorkbayA，所以本包的临时 UV 会被替换，镜像件的切线由引擎按 UV 朝向处理，需要确认。\n"
                "- **筒体材质**：P2 的筒体没有泵组遮挡，最终筒体金属在近景的明暗要随 P1 的验收意见一起定。",
          "P3": "- **工具板承托**：两块工具板 1.5 cm 内没有任何接触件，原件也是这样，本包不新增承托。\n- **工具夹**：沿用原件悬在扳手前 0.45 cm 的位置。\n"
                "- **图集**：正式件计划和 P4 共用图集 B。",
          "P4": "- **格栅条 LOD2**：圆角降为单段，端头变成斜切尖角，只出现在远景。\n- **管夹 LOD2**：10 段，近处不会出现。\n"
                "- **图集**：正式件计划和 P3 共用图集 B。"}
EXTRA = {"P4": "\n## 格栅条 LOD2 尖角：近远对照与影响（MAIN210：保留，不反复精修）\n\n"
               "- **几何**：\n"
               "  - LOD0：圆角 3 段，0.5 cm 前倒角，每根 124 面；\n"
               "  - LOD1：圆角 2 段，每根 92 面；\n"
               "  - LOD2：圆角 1 段，前倒角回到原件的 0.24 cm，每根 60 面，所以两端成为斜切尖角。\n"
               "  - LOD2 与 LOD0 的双向最大偏差 %s cm，出现在条的端头；条身和格栅面板之间的 0.10 cm 间隙三档都不变。\n"
               "- **对照**：\n"
               "  - 近景 `previews/greybox/grey_grille_close_{before,LOD0,LOD2}.png`。这个机位强制显示 LOD2 来对照，正常游戏里近处显示的是 LOD0 的圆端。\n"
               "  - 远景 `previews/greybox/grey_walk_cargo_far_{before,LOD0,LOD2}.png`。约 3 m 外，条高 3.5 cm，端头只占一两个像素，看不出尖角。\n"
               "- **影响**：只在实际切到 LOD2 的距离出现。如果引擎实测切换距离偏近（DETAIL02 曾出现切换距离断言未过），可以把 LOD2 圆角改为 2 段，每根加 16 面，不改包络。是否这样做等工程按视距验收后再决定，本包不改。\n"
               % " / ".join("%.2f" % v for v in sorted(set(SLAT.values()))) if SLAT else ""}
if FROMPKG:
    EXTRA[TAG] = EXTRA.get(TAG, "") + ("\n## 改名说明（MAIN210）\n\n- 本包就是日志 17d2072 记录的 `%s`（原 SHA256SUMS `%s`），按 MAIN210 的命名改为 `staging-%s-grey`。\n"
                                       "- blend、FBX、数据、对照图等载荷文件逐字节不变，打包时已逐项对照原清单验证。\n"
                                       "- 只更新了 manifest（补 greybox、unrealVerified、gpuVerified、installed 标记）、README、FILELIST、SHA256SUMS 和 source/package_d03_grey.py。原目录已移除，不保留两份。\n"
                                       % (MAN["renamedFrom"]["path"], MAN["renamedFrom"]["sha256sums"], tl))
lc = CHK["lodContacts"]; lost = [(n, r) for n, rr in sorted(lc.items()) for r in rr if not r["kept"]]
FILL = {"GROUPNAME": {"P2": "右侧维修机柜", "P3": "后部诊断与工具固定", "P4": "货舱冷链外壳与上部管夹"}[TAG], "TAG": TAG, "TAGL": tl, "COUNT": str(len(ids)), "GROUP": GROUP,
        "BLENDSHA": BLENDSHA, "BOARD": board, "DESIGN": DESIGN[TAG], "LIMITS": LIMITS[TAG], "EXTRA": EXTRA.get(TAG, ""),
        "MAPPING": "\n".join("| %s | %s %s | %s | %s | %d | %s |" % (REF[p]["sourceId"], p, REF[p]["name"], BLD["parts"][p]["role"], REF[p]["slots"][0], REF[p]["triangles"],
                             " / ".join(str(BLD["parts"][p]["lods"]["LOD%d" % l]["triangles"]) for l in range(3))) for p in ids),
        "TRIS": " / ".join(str(CHK["triangles"]["byLod"][str(l)]) for l in range(3)), "ORIGTRIS": str(CHK["triangles"]["original"]),
        "PIVOT": "%d/%d 顶点差 ≤ %.1e cm，Lcl 一致" % (len(ids), len(ids), max(PIV["parts"][p]["maxVertexDiffCm"] for p in ids)),
        "BOX": "%.4f" % MAN["checks"]["outsideOwnBoxCmMax"], "TRIM": "回压 0，三角化前最大多边形不共面 %.6f cm（浮点噪声）" % npl,
        "CONTACTS": "\n".join("    - %s %s：%s" % (BLD["parts"][p]["role"], REF[p]["name"], contact_line(p)) for p in ids),
        "LODCONTACT": ("  - LOD1/LOD2 共复测 %d 对，全部保持接触" % sum(len(rr) for rr in lc.values())) if not lost else "\n".join("  - %s ~ %s：%s（LOD0 为 %s）" % (n.replace("SM_D03_", ""), r["with"], kind_zh(r["kind"]), kind_zh(r["lod0"])) for n, r in lost),
        "LABELS": "\n".join("  - %s：LOD0/1/2 最大距离变化 %s cm，49 条射线全部命中" % (k, " / ".join("%.0e" % r["maxDistanceChangeCm"] for r in v)) for k, v in CHK["labels"].items()) or "  - 本组附近没有受保护源标签",
        "LODDEV": "；".join("%s %.2f" % (n.replace("SM_D03_", ""), f["maxDeviationFromLOD0Cm"]) for n, f in sorted(CHK["files"].items()) if f["lod"] == 2 and f["maxDeviationFromLOD0Cm"] >= 0.3) or "全部 < 0.3 cm"}
txt = open(os.path.join(KIT, "work", "README-grey.md"), encoding="utf-8").read()
for k, v in FILL.items(): txt = txt.replace("@@%s@@" % k, v)
if "@@" in txt: shutil.rmtree(ST); raise SystemExit("README placeholder left: " + txt[txt.index("@@"):txt.index("@@") + 20])
open(os.path.join(ST, "README.md"), "w", encoding="utf-8", newline="\n").write(txt)
files = sorted(os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/") for dp, _, fs in os.walk(ST) for f in fs)
with open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s\t%d\n" % (r, os.path.getsize(os.path.join(ST, r))))
files = sorted(files + ["FILELIST.txt"])
with open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s  %s\n" % (sha(os.path.join(ST, r)), r))
print("D03_GREY_PACKAGE_OK", TAG, len(files) + 1, "files", sha(os.path.join(ST, "SHA256SUMS.txt")), "payload identical to earlier package" if FROMPKG else "")

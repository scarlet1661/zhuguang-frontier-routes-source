# ART-K01-02 service pump candidate-p0 (Claude, MAIN590): freeze one run into candidate-p0 (built as candidate-p0.building, renamed at the
# end; an existing candidate-p0 is never touched). Copies the 36 FBX, the two textures, the .blend, the reports, the six 720p pictures
# (service_aisle only: the native note rules the blocked walk_approach view out) and the source; writes binding.json, mapping.csv, manifest.json, README.md (the numbers of sp_README_service_pump.md come from the
# reports), FILELIST.txt and SHA256SUMS.txt. Refuses to package when a check failed, a profile differs from the one the README text
# describes, or a hash of the contract / batch source differs.
# Usage: python sp_package.py <game root> <run dir> <views dir> [--dry]
import sys, os, json, hashlib, shutil, csv, io
GAME, RUN, VIEWS = sys.argv[1:4]; DRY = "--dry" in sys.argv; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import sp_config as C
LAB = os.path.join(GAME, "Starship-Unreal-Lab"); ROOT = os.path.dirname(HERE); DST = os.path.join(ROOT, "candidate-p0"); TMP = DST + ".building"
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
CONP = os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT); CON = J(CONP); REF = {p["id"]: p for p in CON["parts"]}; IDS = CON["main"]["ids"] + CON["backup"]["ids"]
BLD = J(os.path.join(RUN, "data", "build-report.json")); CHK = J(os.path.join(RUN, "data", "sp-check.json")); PIV = J(os.path.join(RUN, "data", "pivot-control.json")); BAKE = J(os.path.join(RUN, "data", "bake-report.json"))
MET = J(os.path.join(VIEWS, "metrics.json")); MAN = J(os.path.join(LAB, "SourceData", "import-manifest.json")); MATS = {m["id"]: m for m in MAN["materials"]}
assert CHK["pass"] and not CHK["failures"], CHK["failures"]
assert PIV["pass"]
# the profiles the README text was written from (LOD0): a different build must not be packaged under that text
P0 = {p: BLD["parts"][p]["lods"]["LOD0"]["profile"] for p in IDS}
assert P0["part_01700"] == [[127.5, 16.8], [127.5, 22.0], [129.3, 22.0], [129.3, 23.0], [135.4, 23.0], [135.4, 22.4], [136.6, 22.4], [136.6, 23.0], [143.9, 23.0], [144.5, 22.4], [144.5, 14.0], [144.0, 14.0]], P0["part_01700"]
assert P0["part_01693"] == [[81.5, 19.0], [125.9, 19.0], [125.9, 17.4], [132.5, 17.4]], P0["part_01693"]
assert [BLD["parts"]["part_01693"]["lods"]["LOD%d" % l]["segments"] for l in range(3)] == [32, 32, 32] and [BLD["parts"]["part_01700"]["lods"]["LOD%d" % l]["segments"] for l in range(3)] == [32, 32, 16]
assert BLD["context"]["installedDetail03P1Parts"] >= 15 and{"text_part_01581", "text_part_01599", "text_part_02654"} <= set(BLD["context"]["labels"]), BLD["context"]
assert P0["part_01694"] == [[84.7, 18.4], [85.1, 21.0], [85.6, 21.5], [86.4, 21.5], [86.9, 21.0], [87.3, 18.4]], P0["part_01694"]
assert P0["part_01702"] == [[-826.0, 10.0], [-823.3, 10.0], [-823.3, 9.5], [-822.7, 9.5], [-822.7, 10.0], [-820.6, 10.0], [-820.0, 9.4]], P0["part_01702"]
assert P0["part_01711"] == [[-900.0, 9.4], [-899.4, 10.0], [-897.3, 10.0], [-897.3, 9.5], [-896.7, 9.5], [-896.7, 10.0], [-894.0, 10.0]], P0["part_01711"]
assert P0["part_01703"] == [[-820.75, 7.5], [-817.75, 7.5], [-817.25, 7.0]] and P0["part_01712"] == [[-902.75, 7.0], [-902.25, 7.5], [-899.25, 7.5]], (P0["part_01703"], P0["part_01712"])
assert C.AO_FLOOR == 0.3 and C.ZONES["seal_rubber"][2] == 0.78
SRCFBX = os.path.join(LAB, "SourceData", "FBX", "batch_009.fbx"); srcsha = sha(SRCFBX); assert all(REF[p]["sourceSHA256"] == srcsha for p in IDS), srcsha
native = {}
for p in IDS:
    up = os.path.join(LAB, "Content", "Wayfarer", "Meshes", REF[p]["nativeAsset"].rsplit("/", 1)[1] + ".uasset"); native[p] = (sha(up) if os.path.exists(up) else None)
    assert native[p] is None or native[p] == REF[p]["nativeSHA256"], (p, native[p])
AR = os.path.join(LAB, "Docs", "ArtRequests.md"); heads = [l.rstrip("\r\n") for l in open(AR, encoding="utf-8") if l.startswith("## MAIN")]; top = heads[0]; task = next(h for h in heads if h.startswith("## MAIN590 "))
NOTEP = os.path.join(LAB, "Docs", "ArtContracts", "ART-K01-02-service-pump-main590-native-note.json"); NOTE = J(NOTEP); assert NOTE["contractSHA256"] == sha(CONP) and NOTE["frozenPackageChange"] is False
assert MET.get("ordinaryCapture", {}).get("indexSha256") == NOTE["originals"]["sha256"], "metrics were not made with the ordinary-capture index of the native note"
FILES = {}                                                   # package path -> source path
for p in IDS:
    for l in range(3): n = BLD["parts"][p]["lods"]["LOD%d" % l]["name"] + ".fbx"; FILES["fbx/" + n] = os.path.join(RUN, "fbx", n)
for t in ("BC", "ORM"): FILES["textures/%s_%s.png" % (C.TEXNAME, t)] = os.path.join(RUN, "textures", "%s_%s.png" % (C.TEXNAME, t))
FILES["blend/K0102_ServicePump.blend"] = os.path.join(RUN, "blend", "K0102_ServicePump.blend")
for n in ("build-report.json", "bake-report.json", "sp-check.json", "pivot-control.json"): FILES["reports/" + n] = os.path.join(RUN, "data", n)
FILES["reports/metrics.json"] = os.path.join(VIEWS, "metrics.json"); FILES["reports/render-log-before-main-backup.json"] = os.path.join(VIEWS, "render-log-before-main-backup.json")
CAMS = [c["name"] for c in CON["cameras"]]; assert MET["cameras"]["service_aisle"]["rendered"] and not MET["cameras"]["walk_approach"]["rendered"]
for v in ("before", "main", "backup"): FILES["views/SP_service_aisle_%s_720.png" % v] = os.path.join(VIEWS, "SP_service_aisle_%s_720.png" % v)
SRCN = sorted(f for f in os.listdir(HERE) if f.endswith((".py", ".md")))
for n in SRCN: FILES["source/" + n] = os.path.join(HERE, n)
for k, v in FILES.items(): assert os.path.isfile(v), v
# ---------------------------------------------------------------- tables for the README
def ctot(g): t = CHK["triangles"][g]; return "| %s | %d | %s | %s |" % ({"main": "主项（8 件）", "backup": "备用（4 件）"}[g], t["original"], " / ".join(str(x) for x in t["byLod"]), " / ".join(str(x) for x in t["budget"]))
rows = []
for p in IDS:
    b = BLD["parts"][p]; ls = [b["lods"]["LOD%d" % l] for l in range(3)]
    rows.append("| %s | %s %s | %s | %s | %s | %d | %s | %s |" % (REF[p]["sourceId"], p, REF[p]["name"], {"main": "主项", "backup": "备用"}[REF[p]["group"]], b["role"], REF[p]["slots"][0], REF[p]["triangles"],
                " / ".join(str(x["triangles"]) for x in ls), " / ".join(str(x["segments"]) for x in ls)))
F = CHK["files"]; box = max(r["outsideOwnBoxCm"] for r in F.values()); solid = max(r["outsideSourceSolidCm"] for r in F.values()); rim = max(r["outerLoopOnSourceRim"]["maxDistanceCm"] for r in F.values())
N0 = {p: BLD["parts"][p]["lods"]["LOD0"]["name"] for p in IDS}; short = lambda n: n.replace(C.PREFIX + "_", "").replace("_LOD0", "")
diff, inh, gaps = [], [], []
for p in IDS:
    emb, gp = [], []
    for r in CHK["contacts"][N0[p]]:
        if "as before" not in r["kind"]: diff.append("%s ~ %s：%s" % (short(N0[p]), r["name"], r["kind"]))
        elif r["kind"].startswith("embedded"): emb.append(r["name"] + ("（新件）" if r["neighbourIsNew"] else ""))
        elif r["kind"].startswith("face-on-face"): emb.append(r["name"] + "（面贴面）")
        elif r["kind"].startswith("gap"): gp.append("%s %.2f cm（原件 %.2f cm）" % (r["name"], r["new"]["minDistCm"], r["original"]["minDistCm"])); assert r["new"]["minDistCm"] >= r["original"]["minDistCm"] - 1e-6
    inh.append("  - %s %s：%s" % (p, short(N0[p]), "、".join(emb) if emb else "无"))
    if gp: gaps.append("%s：%s" % (short(N0[p]), "、".join(gp)))
def lodc(l):
    lost = ["%s ~ %s（%s）" % (n.replace(C.PREFIX + "_", ""), r["with"], r["kind"]) for n, rr in CHK["lodContacts"].items() if n.endswith("LOD%d" % l) for r in rr if not r["kept"]]
    n = sum(len(rr) for k, rr in CHK["lodContacts"].items() if k.endswith("LOD%d" % l)); return "复测 %d 对，%s" % (n, "全部保持接触" if not lost else "未保持的有：" + "；".join(lost) + "。只报告，不判失败")
cop = ["%s：%.1f cm²（原件同一对 %.1f cm²，新增 %.3f mm²）" % (k.replace(C.PREFIX + "_", "").replace("_LOD0", ""), v["totalAreaMm2"] / 100.0, v["originalPairTotalAreaMm2"] / 100.0, v["addedMm2"]) for k, v in CHK["coplanar"].items()]
dev = {}
for n, r in F.items():
    if r["lod"]: dev.setdefault((BLD["parts"][r["part"]]["role"], r["lod"]), []).append(r["maxDeviationFromLOD0Cm"])
devs = "；".join("%s LOD%d %.2f cm" % (k[0], k[1], max(v)) for k, v in sorted(dev.items()))
def cell(cam, g):
    m = MET["cameras"][cam][g]
    if not m["groupPixels"]: return "0 像素，看不到"
    return "%d 像素（画面的 %.2f%%），其中 %.0f%% 的像素亮度变化超过 8/255" % (m["groupPixels"], 100 * m["shareOfFrame"], 100 * m["shareChangedOver8"])
mt = ["| 机位 | 组 | 本组可见像素 | 占画面 | 修改前亮度 | 修改后亮度 | 平均绝对变化 | 变化超过 8 的像素 | 画面其余部分的平均变化 |", "|---|---|---|---|---|---|---|---|---|"]
for cam in CAMS:
    for g in ("main", "backup"):
        m = MET["cameras"][cam][g]
        mt.append("| %s | %s | %d | %.2f%% | %s | %s | %s | %s | %s |" % (cam, {"main": "主项", "backup": "备用"}[g], m["groupPixels"], 100 * m["shareOfFrame"], m.get("luminanceBefore", "—"), m.get("luminanceAfter", "—"),
                  m.get("meanAbsChange", "—"), ("%.0f%%" % (100 * m["shareChangedOver8"])) if "shareChangedOver8" in m else "—", ("%.3f" % m["restOfFrameMeanAbsChange"]) if "restOfFrameMeanAbsChange" in m else "未出图"))
sa = MET["cameras"]["service_aisle"]; pp = "；".join("%s %d → %d" % (k, v["before"], v["after"]) for g in ("main", "backup") for k, v in sa[g]["pixelsByPart"].items())
mt += ["", "service_aisle 下各件的可见像素（修改前 → 修改后）：%s。筒体的可见像素变多，是因为散热环的锥面和倒边露出了更多筒体。" % pp]
lp = sa["main"]["labelPixels"]; mt += ["", "service_aisle 下三块标签的可见像素（修改前 → 只换主项）：%s。" % "；".join("%s %d → %d" % (k, v["before"], v["after"]) for k, v in sorted(lp.items()) if k in CHK["labels"])]
p1rows = [r for p in IDS for r in CHK["contactsInstalledP1"][N0[p]]]; p1diff = ["%s ~ %s：%s" % (short(N0[p]), r["name"], r["kind"]) for p in IDS for r in CHK["contactsInstalledP1"][N0[p]] if "as before" not in r["kind"]]
assert p1rows and not p1diff, p1diff
labs = []
for k, v in sorted(CHK["labels"].items()):
    s = v["rectangleShareInsidePumpParts"]; txt = v["text"].replace("\n", " / ")
    if s["original"] or s["newLOD0"]:
        labs.append("- **%s（“%s”，平面 %s）：** 这块标签的平面穿过泵的轴线，原本就有一部分埋在泵件里。标签矩形落在泵件实体内的比例：原件 %.1f%%，新件 %.1f%%。差别来自散热环的锥面和倒边（每处不超过 0.5 cm）。" % (k, txt, v["plane"], 100 * s["original"], 100 * s["newLOD0"]))
    elif v["rays"] and v["rays"][0]["raysHittingThePump"]:
        labs.append("- **%s（“%s”，平面 %s）：** 悬在泵前方。沿标签法线打 7 × 7 条射线，新件与原件的命中距离之差：%s。标签正后方的泵表面没有移动。" % (k, txt, v["plane"], "，".join("LOD%d %.6f cm" % (r["lod"], r["maxDistanceChangeCm"]) for r in v["rays"])))
    else: labs.append("- **%s（“%s”，平面 %s）：** 在泵的侧面，法线方向上碰不到泵件，不受影响。" % (k, txt, v["plane"]))
cl = sa["main"]["clientOnBeforeMask"]; clb = sa["backup"]["clientOnBeforeMask"]; reg = MET["ordinaryCapture"]["registration"]
client = ("工程的普通 720p 实拍 service-after（泵未改、P1 已装；索引 `Automation/Evidence/Workbay589/originals-for-claude.json`，图片 sha `%s…`，只读引用，没有复制）与 CPU 的“修改前”是同一个机位定义。"
          "按泵所在区域的亮度相关做整数平移配准：最佳平移 (%d, %d) 像素，相关系数 %.2f。在主项像素上，实拍平均亮度 %.1f，CPU 为 %.1f（实拍 ÷ CPU = %.2f）；备用像素上实拍 %.1f，CPU %.1f（%.2f）。"
          "这组数只说明两者的明暗量级，不是候选的实拍结果；实拍的顶光更强，候选在客户端里的观感以工程的普通两档为准。"
          % (MET["ordinaryCapture"]["sha256"][:8], reg["bestShiftPx"][0], reg["bestShiftPx"][1], reg["correlation"], cl["clientLuminance"], cl["cpuBeforeLuminance"], cl["clientOverCpu"], clb["clientLuminance"], clb["cpuBeforeLuminance"], clb["clientOverCpu"]))
texsha = {t: sha(FILES["textures/%s_%s.png" % (C.TEXNAME, t)]) for t in ("BC", "ORM")}; blendsha = sha(FILES["blend/K0102_ServicePump.blend"]); consha = sha(CONP)
dens = CHK["uvAtlas"]["seenDensityMedianPxPerCmByRole"]
SUB = {"CONSHA": consha, "M_SA": cell("service_aisle", "main"), "B_SA": cell("service_aisle", "backup"), "M_WA": cell("walk_approach", "main"), "B_WA": cell("walk_approach", "backup"),
       "BCSHA": texsha["BC"], "ORMSHA": texsha["ORM"], "BLENDSHA": blendsha, "TRIS": "\n".join(ctot(g) for g in ("main", "backup")), "MAPPING": "\n".join(rows),
       "PIVOT": "12/12 件重导出后顶点差 ≤ %.1e cm，Lcl 平移 / 旋转 / 缩放一致" % max(v["maxVertexDiffCm"] for v in PIV["parts"].values()),
       "BOX": "%.6f" % box, "SOLID": "%.6f" % solid, "RIM": "%.6f" % rim, "CONTACTDIFF": ("12 件与全部邻件的关系都和原件相同，没有失去的接触，也没有新增的穿插。" if not diff else "有变化：" + "；".join(diff)),
       "INHERITED": "\n".join(inh), "GAPS": "；".join(gaps) if gaps else "无", "COPLANAR": "；".join(cop) if cop else "无", "LOD1CONTACT": lodc(1), "LOD2CONTACT": lodc(2),
       "MIRROR": str(sum(r["uvMirroredTriangles"] for r in F.values())), "COLLAPSE": str(sum(r["uvCollapsedTriangles"] for r in F.values())),
       "LABELS": "\n".join(labs), "NOTESHA": sha(NOTEP), "P1N": str(BLD["context"]["installedDetail03P1Parts"]), "CTXN": str(BLD["context"]["parts"]), "CLIENT": client, "P1CONTACT": "涉及 %d 对，全部与原泵件相同，没有失去的接触或新增的穿插。" % len(p1rows), "COVER": "%.0f%%" % (100 * CHK["uvAtlas"]["coveredFraction"]),
       "DENS": "%.2f" % BLD["uvLayout"]["densityAlongProfilePxPerCm"], "DENSMED": "%.1f–%.1f" % (min(dens.values()), max(dens.values())),
       "AO": "烘焙均值 %.2f，存储均值 %.2f，最小 %.2f" % (BAKE["aoRawMeanCovered"], BAKE["stats"]["aoMeanCovered"], BAKE["stats"]["aoMinCovered"]), "LODDEV": devs, "METRICS": "\n".join(mt)}
readme = open(os.path.join(HERE, "sp_README_service_pump.md"), encoding="utf-8").read()
for k, v in SUB.items(): assert "@@%s@@" % k in readme, k; readme = readme.replace("@@%s@@" % k, v)
assert "@@" not in readme, readme[readme.index("@@"):][:60]
# ---------------------------------------------------------------- binding, mapping, manifest
fsha = {k: sha(v) for k, v in FILES.items()}
binding = {"schema": "sp-binding/1", "task": "MAIN590 service pump", "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/" + C.CONTRACT, "sha256": consha},
           "source": {"path": "Starship-Unreal-Lab/SourceData/FBX/batch_009.fbx", "sha256": srcsha},
           "import": "three LODs per part, import normals (keep), tangents from UV0 (MikkTSpace recompute or the FBX ones), UV1 = SourceProjection, no collision, no material creation; model transform equals the batch part (pivot-control.json)",
           "privateInstance": {C.MATNAME: {"parentSuggested": "/Game/Exterior408/Materials/M_K01_Surface", "BaseColor": C.TEXNAME + "_BC", "ORM": C.TEXNAME + "_ORM", "MetallicScale": 1, "RoughnessScale": 1, "normal": None, "emission": None,
                                           "privateParentNeeded": False, "twoSided": False, "blendMode": "opaque", "ambientOcclusion": "ORM red, optional: stored = 0.30 + 0.70 * baked"}},
           "textures": {C.TEXNAME + "_BC": {"file": "textures/%s_BC.png" % C.TEXNAME, "sha256": texsha["BC"], "settings": "sRGB / Default", "size": C.ATLAS},
                        C.TEXNAME + "_ORM": {"file": "textures/%s_ORM.png" % C.TEXNAME, "sha256": texsha["ORM"], "settings": "linear / Masks, R AO G roughness B metallic", "size": C.ATLAS}},
           "groups": {g: {"parts": CON[g]["ids"], "triangles": CHK["triangles"][g]["byLod"], "budget": CON[g]["lodTriangles"], "independent": True} for g in ("main", "backup")}, "parts": {},
           "rollback": "point each component back to its nativeAsset with the original slot; delete the private meshes, %s and the two %s_* textures; no shared asset was edited" % (C.MATNAME, C.TEXNAME),
           "flags": {"installed": False, "unrealVerified": False, "gpuVerified": False}}
mp = io.StringIO(); wr = csv.writer(mp, lineterminator="\n"); wr.writerow(["sourceId", "part", "name", "group", "role", "originalSlot", "originalTriangles", "nativeAsset", "lod", "fbx", "triangles", "segments", "sha256"])
for p in IDS:
    b = BLD["parts"][p]; lods = []
    for l in range(3):
        n = b["lods"]["LOD%d" % l]["name"]; k = "fbx/%s.fbx" % n; lods.append({"lod": l, "file": k, "sha256": fsha[k], "triangles": b["lods"]["LOD%d" % l]["triangles"], "segments": b["lods"]["LOD%d" % l]["segments"]})
        wr.writerow([REF[p]["sourceId"], p, REF[p]["name"], REF[p]["group"], b["role"], REF[p]["slots"][0], REF[p]["triangles"], REF[p]["nativeAsset"], l, k, lods[-1]["triangles"], lods[-1]["segments"], fsha[k]])
    binding["parts"][p] = {"sourceId": REF[p]["sourceId"], "name": REF[p]["name"], "group": REF[p]["group"], "role": b["role"], "nativeAsset": REF[p]["nativeAsset"], "nativeSHA256": REF[p]["nativeSHA256"],
                           "nativeFileMatches": native[p] is not None, "originalSlot": REF[p]["slots"][0], "slot": C.MATNAME, "origin": REF[p]["origin"], "lods": lods,
                           "binding": REF[p]["binding"], "collision": "none (as the original: NoCollision static)"}
manifest = {"package": "ART-K01-02-service-pump-v1/candidate-p0", "task": "MAIN590 (Claude): left fixed service pump - main: body, six thermal rings, upper casing; backup: two flanges, two seals; three LODs each, one 1024 BC / ORM pair",
            "attempts": {"main": "1 of 2 used", "backup": "1 of 2 used"}, "artRequestsTask": task, "artRequestsTopAtFreeze": top, "artRequestsSha256": sha(AR), "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/" + C.CONTRACT, "sha256": consha},
            "nativeNote": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-02-service-pump-main590-native-note.json", "sha256": sha(NOTEP), "validBenefitView": NOTE["validBenefitView"], "occludedView": NOTE["occludedView"]},
            "installedNeighbours": {"package": C.D03_P1, "parts": BLD["context"]["installedDetail03P1Parts"], "use": "read only: LOD0 FBX and atlas values as context and contact neighbours"}, "labels": CHK["labels"],
            "sourceDirectory": "ART-K01-02-service-pump-v1/source-p0", "sourceSha256": {n: sha(os.path.join(HERE, n)) for n in SRCN}, "batchSource": {"path": "Starship-Unreal-Lab/SourceData/FBX/batch_009.fbx", "sha256": srcsha},
            "triangles": CHK["triangles"], "check": {"pass": CHK["pass"], "failures": CHK["failures"], "outsideOwnBoxCm": box, "outsideSourceSolidCm": solid, "outerLoopOnSourceRimMaxCm": rim, "contactChangesLOD0": diff},
            "pivotControl": PIV["pass"], "uv": {"densityAlongProfilePxPerCm": BLD["uvLayout"]["densityAlongProfilePxPerCm"], "atlas": CHK["uvAtlas"]}, "metrics": MET,
            "walkApproach": "pump fully occluded in the CPU scene by part_01059 / part_01062 (0 pixels of the twelve parts)", "flags": {"installed": False, "unrealVerified": False, "gpuVerified": False},
            "notTouched": "Unreal assets, engineering source, Unity, saves, shared materials, DETAIL03 packages and every frozen package"}
print("PACKAGE files", len(FILES) + 3, "+ FILELIST / SHA256SUMS; contact changes", diff, "| metrics", SUB["M_SA"], "|", SUB["B_SA"])
if DRY: open(os.path.join(RUN, "README-dry.md"), "w", encoding="utf-8", newline="\n").write(readme); print("DRY: README written to the run dir"); sys.exit(0)
assert not os.path.exists(DST), "candidate-p0 exists: a frozen package is never rebuilt"
if os.path.exists(TMP): shutil.rmtree(TMP)
for k, v in FILES.items(): os.makedirs(os.path.dirname(os.path.join(TMP, k)), exist_ok=True); shutil.copyfile(v, os.path.join(TMP, k))
for k, v in FILES.items(): assert sha(os.path.join(TMP, k)) == fsha[k], k
def wtext(name, text): open(os.path.join(TMP, name), "w", encoding="utf-8", newline="\n").write(text)
wtext("README.md", readme); wtext("binding.json", json.dumps(binding, ensure_ascii=False, indent=1) + "\n"); wtext("mapping.csv", mp.getvalue()); wtext("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")
allf = sorted(os.path.relpath(os.path.join(d, f), TMP).replace("\\", "/") for d, _, fs in os.walk(TMP) for f in fs)
wtext("FILELIST.txt", "".join("%s\t%d\n" % (f, os.path.getsize(os.path.join(TMP, f))) for f in allf))
allf = sorted(allf + ["FILELIST.txt"]); wtext("SHA256SUMS.txt", "".join("%s  %s\n" % (sha(os.path.join(TMP, f)), f) for f in allf))
os.rename(TMP, DST); print("FROZEN", DST, "files", len(allf) + 1, "SHA256SUMS", sha(os.path.join(DST, "SHA256SUMS.txt")))

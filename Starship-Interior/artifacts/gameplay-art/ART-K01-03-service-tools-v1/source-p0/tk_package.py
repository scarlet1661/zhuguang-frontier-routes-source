# ART-K01-03 service tools candidate-p0 (Claude, MAIN595): freeze one run into candidate-p0 (built as candidate-p0.building, renamed at the
# end; an existing candidate-p0 is never touched). Copies the 36 FBX, the two textures, the .blend, the reports, the pictures and the source;
# writes binding.json, mapping.csv, manifest.json, README.md (numbers of tk_README_service_tools.md come from the reports), FILELIST.txt and
# SHA256SUMS.txt. Refuses to package when a check failed, a design value differs from the one the README text describes, or a hash of the
# contract / batch source / ordinary-capture index differs. The backup (handwheel) is a stop report: no handwheel file is packaged.
# Usage: python tk_package.py <game root> <run dir> <views dir> <attempt-1 views dir> [--dry]
import sys, os, json, hashlib, shutil, csv, io
import numpy as np
from PIL import Image
GAME, RUN, VIEWS, V1 = sys.argv[1:5]; DRY = "--dry" in sys.argv; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import tk_config as C
LAB = os.path.join(GAME, "Starship-Unreal-Lab"); ROOT = os.path.dirname(HERE); DST = os.path.join(ROOT, "candidate-p0"); TMP = DST + ".building"
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
CONP = os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT); CON = J(CONP); REF = {p["id"]: p for p in CON["parts"]}; MAIN = CON["main"]["parts"]; BACK = CON["backup"]["parts"]
BLD = J(os.path.join(RUN, "data", "build-report.json")); CHK = J(os.path.join(RUN, "data", "tk-check.json")); PIV = J(os.path.join(RUN, "data", "pivot-control.json")); BAKE = J(os.path.join(RUN, "data", "bake-report.json")); MET = J(os.path.join(VIEWS, "metrics.json"))
assert CHK["pass"] and not CHK["failures"], CHK["failures"]
assert PIV["pass"]
# the design values the README text was written from
assert C.BAR_FRONT == [(1.8, 0.0), (1.5, 0.475), (1.2, 0.95), (0.85, 0.95), (0.7, 0.62), (0.0, 0.62), (-0.7, 0.62), (-0.85, 0.95), (-1.2, 0.95), (-1.5, 0.475), (-1.8, 0.0)]
assert C.SHAFT_Z == [(90.0, "round"), (91.9, "round"), (92.9, "bar"), (108.0, "bar"), (109.0, "round"), (117.0, "round"), (118.0, "bar"), (137.1, "bar"), (138.1, "round"), (140.0, "round")]
assert C.HEAD_HEX[1] == (-0.85, 0.85) and C.RING_HEX[1] == (0.3, 0.5) and C.RING_SEG == (32, 16, 8) and C.AO_FLOOR == 0.3
assert C.ZONES["tool_polished"][1:] == ((0.66, 0.69, 0.69), 0.42, 0.8) and C.ZONES["tool_satin"][1:] == ((0.486, 0.537, 0.537), 0.61, 0.8) and C.ZONES["tool_dark"][1:] == ((0.25, 0.27, 0.275), 0.72, 0.6)
assert C.ZONES["wheel_coat"][1:] == ((0.573, 0.416, 0.224), 0.38, 0.0) and C.ZONES["wheel_metal"][1:] == ((0.56, 0.595, 0.59), 0.34, 1.0)
srcsha = {}
for p in MAIN + BACK:
    f = os.path.join(LAB, *REF[p]["sourceFBX"].split("/")); srcsha.setdefault(f, sha(f)); assert srcsha[f] == REF[p]["sourceSHA256"], p
native = {}
for p in MAIN:
    up = os.path.join(LAB, "Content", "Wayfarer", "Meshes", REF[p]["nativeAsset"].rsplit("/", 1)[1] + ".uasset"); native[p] = sha(up) if os.path.exists(up) else None
AR = os.path.join(LAB, "Docs", "ArtRequests.md"); heads = [l.rstrip("\r\n") for l in open(AR, encoding="utf-8") if l.startswith("## MAIN")]; top = heads[0]; task = next(h for h in heads if h.startswith("## MAIN595 "))
assert MET["ordinaryCapture"]["indexSha256"] == CON["evidence"]["sha256"]
FILES = {}
for p in MAIN:
    for l in range(3): n = BLD["parts"][p]["lods"]["LOD%d" % l]["name"] + ".fbx"; FILES["fbx/" + n] = os.path.join(RUN, "fbx", n)
for t in ("BC", "ORM"): FILES["textures/%s_%s.png" % (C.TEXNAME, t)] = os.path.join(RUN, "textures", "%s_%s.png" % (C.TEXNAME, t))
FILES["blend/K0103_ServiceTools.blend"] = os.path.join(RUN, "blend", "K0103_ServiceTools.blend")
for n in ("build-report.json", "bake-report.json", "tk-check.json", "pivot-control.json"): FILES["reports/" + n] = os.path.join(RUN, "data", n)
FILES["reports/metrics.json"] = os.path.join(VIEWS, "metrics.json"); FILES["reports/render-log-before-main-backup.json"] = os.path.join(VIEWS, "render-log-before-main-backup.json")
CAMS = [c["name"] for c in CON["cameras"]]
for cam in CAMS:
    for v in ("before", "main"): FILES["views/TK_%s_%s_720.png" % (cam, v)] = os.path.join(VIEWS, "TK_%s_%s_720.png" % (cam, v))
    FILES["views/TK_%s_attempt1_720.png" % cam] = os.path.join(V1, "TK_%s_main_720.png" % cam)
FILES["views/TK_board_backup_720.png"] = os.path.join(VIEWS, "TK_board_backup_720.png")
SRCN = sorted(f for f in os.listdir(HERE) if f.endswith((".py", ".md")))
for n in SRCN: FILES["source/" + n] = os.path.join(HERE, n)
for k, v in FILES.items(): assert os.path.isfile(v), v
# ---------------------------------------------------------------- numbers for the README
Wt = np.array([0.2126, 0.7152, 0.0722])
def lum(p): return np.asarray(Image.open(p).convert("RGB"), float) @ Wt
att = ["| 机位 | 工具像素 | 修改前 | 第 1 次 | 第 2 次（交付） |", "|---|---|---|---|---|"]; attempts = {}
for cam in CAMS:
    zb = np.load(os.path.join(VIEWS, "%s_before_ids.npz" % cam)); nb = {int(k): v for k, v in J(os.path.join(VIEWS, "%s_before_ids-names.json" % cam)).items()}; x0, y0, x1, y1 = [int(v) for v in zb["box"]]
    kb = [k for k, n in nb.items() if any(n == "SRC_%s_%s" % (p, REF[p]["name"]) for p in MAIN)]; m = np.zeros((720, 1280), bool); m[y0:y1, x0:x1] = np.isin(zb["ids"], kb)
    vals = [float(lum(os.path.join(d, "TK_%s_%s_720.png" % (cam, v)))[m].mean()) for d, v in ((VIEWS, "before"), (V1, "main"), (VIEWS, "main"))]; attempts[cam] = {"pixels": int(m.sum()), "before": round(vals[0], 2), "attempt1": round(vals[1], 2), "attempt2": round(vals[2], 2)}
    att.append("| %s | %d | %.1f | %.1f | %.1f |" % (cam, m.sum(), vals[0], vals[1], vals[2]))
def cell(cam, g):
    m = MET["cameras"][cam][g]
    if not m["groupPixels"]: return "0 像素，看不到"
    return "%d 像素（画面的 %.2f%%），%.0f%% 的像素亮度变化超过 8/255" % (m["groupPixels"], 100 * m["shareOfFrame"], 100 * m["shareChangedOver8"])
rows = []
for p in MAIN:
    b = BLD["parts"][p]; rows.append("| %s | %s %s | %s | (%s) | %d | %s |" % (REF[p]["sourceId"], p, REF[p]["name"], b["role"], ", ".join("%g" % round(x, 1) for x in REF[p]["origin"]), REF[p]["triangles"], " / ".join(str(b["lods"]["LOD%d" % l]["triangles"]) for l in range(3))))
F = CHK["files"]; first = C.TOOLS[0]; clear = []
for p in first:
    for r in CHK["clearance"][p]:
        d = lambda x: "—" if x is None else "%.2f cm" % x
        clear.append("| %s | %s（%s） | %s，%s | %s，%s |" % (C.ROLE[p], r["name"], {"installed": "现装 P3", "batch": "批次原件", "new": "同一把工具的新件"}[r["neighbourState"].split()[0]], r["original"].split(" (")[0].replace("embedded/intersecting", "嵌入").replace("gap", "间隙"), d(r["originalMinDistCm"]),
                     r["new"].split(" (")[0].replace("embedded/intersecting", "嵌入").replace("gap", "间隙"), d(r["newMinDistCm"])))
sig = lambda t: [[(r["name"][-4:] if not r["neighbourState"].startswith("new") else C.ROLE[r["with"]], r["original"].split(" (")[0], r["new"].split(" (")[0], r["sameClass"]) for r in CHK["clearance"][p]] for p in t]
samepat = all([[(c[1], c[2], c[3]) for c in part] for part in sig(t)] == [[(c[1], c[2], c[3]) for c in part] for part in sig(first)] for t in C.TOOLS)
lodbad = ["%s ~ %s LOD%d：%s" % (p, r["name"], x["lod"], x["kind"]) for p in MAIN for r in CHK["clearance"][p] for x in r["lods"] if x["kind"].split()[0] != r["new"].split()[0]]
dev = {}
for n, r in F.items():
    if r["lod"]: dev.setdefault((r["role"], r["lod"]), []).append(r["maxDeviationFromLOD0Cm"])
mt = ["| 机位 | 组 | 本组可见像素 | 占画面 | 修改前亮度 | 修改后亮度 | 平均绝对变化 | 变化超过 8 的像素 | 画面其余部分的平均变化 |", "|---|---|---|---|---|---|---|---|---|"]
for cam in CAMS:
    for g in ("main", "backup"):
        m = MET["cameras"][cam][g]; mt.append("| %s | %s | %d | %.2f%% | %s | %s | %s | %s | %.3f |" % (cam, {"main": "工具", "backup": "手轮"}[g], m["groupPixels"], 100 * m["shareOfFrame"], m.get("luminanceBefore", "—"), m.get("luminanceAfter", "—"), m.get("meanAbsChange", "—"),
                                         ("%.0f%%" % (100 * m["shareChangedOver8"])) if "shareChangedOver8" in m else "—", m["restOfFrameMeanAbsChange"]))
cl = []
for cam in CAMS:
    c = MET["cameras"][cam]["main"].get("clientOnBeforeMask")
    if c: cl.append("%s 机位最佳平移 (%d, %d) 像素、相关系数 %.2f，工具像素上实拍平均亮度 %.1f、CPU %.1f（实拍 ÷ CPU = %.2f）" % (cam, c["bestShiftPx"][0], c["bestShiftPx"][1], c["correlation"], c["clientLuminance"], c["cpuBeforeLuminance"], c["clientOverCpu"]))
client = ("工程的普通 720p 实拍 rear-after / board-after（工具和手轮都是原件；索引 `Automation/Evidence/Workbay594/originals-for-claude.json`，sha `%s…`，只读引用，没有复制或修改）与 CPU 的“修改前”是同一组机位定义。"
          "按工具所在区域的亮度相关做整数平移配准：%s。相关系数低于 0.5 的机位说明两张图在该区域对不齐，那一行的亮度比值不可用。比值小于 1 表示客户端里这块区域比预览暗，候选在客户端里也会相应更暗。这组数只说明明暗量级，不是候选的实拍结果。" %(MET["ordinaryCapture"]["indexSha256"][:8], "；".join(cl)))
wb = MET["cameras"]["board"]["backup"]; wr = MET["cameras"]["rear"]["backup"]
wheel = "board 机位手轮 %d 像素（画面的 %.2f%%），平均亮度 %.1f → %.1f，平均绝对变化 %.1f，亮度变化超过 8/255 的像素占 %.0f%%；rear 机位手轮 %d 像素。" % (wb["groupPixels"], 100 * wb["shareOfFrame"], wb["luminanceBefore"], wb["luminanceAfter"], wb["meanAbsChange"], 100 * wb["shareChangedOver8"], wr["groupPixels"])
z = lambda k: "(%d, %d, %d) | %.2f | %.2f" % tuple([round(255 * x) for x in C.ZONES[k][1]] + [C.ZONES[k][2], C.ZONES[k][3]])
texsha = {t: sha(FILES["textures/%s_%s.png" % (C.TEXNAME, t)]) for t in ("BC", "ORM")}; blendsha = sha(FILES["blend/K0103_ServiceTools.blend"]); consha = sha(CONP)
ni = BLD["context"]["installedNeighbours"]; dens = sorted(r["texelDensityMedianPxPerCm"] for r in F.values() if r["lod"] == 0)
SUB = {"CONSHA": consha, "M_REAR": cell("rear", "main"), "B_REAR": cell("rear", "backup"), "M_BOARD": cell("board", "main"), "B_BOARD": cell("board", "backup"), "BCSHA": texsha["BC"], "ORMSHA": texsha["ORM"], "BLENDSHA": blendsha,
       "ORIG": str(CHK["triangles"]["original"]), "TRIS": " / ".join(str(x) for x in CHK["triangles"]["byLod"]), "CAPS": " / ".join(str(x) for x in CHK["triangles"]["budget"]), "MAPPING": "\n".join(rows),
       "PIVOT": "12/12 件重导出后顶点差 ≤ %.1e cm，Lcl 平移 / 旋转 / 缩放一致" % max(v["maxVertexDiffCm"] for v in PIV["parts"].values()),
       "BOX": "%.6f" % max(r["outsideOwnBoxCm"] for r in F.values()), "SOLID": "%.6f" % max(r["outsideSourceSolidCm"] for r in F.values()), "Z_POL": z("tool_polished"), "Z_SAT": z("tool_satin"), "Z_DARK": z("tool_dark"),
       "AO": "烘焙均值 %.2f，存储均值 %.2f，最小 %.2f" % (BAKE["aoRawMeanCovered"], BAKE["stats"]["aoMeanCovered"], BAKE["stats"]["aoMinCovered"]), "ATTEMPTS": "\n".join(att),
       "CLEARANCE": "第一把工具的各对关系如下；另外三把是平移副本，%s。\n\n| 工具零件 | 邻件 | 原件的关系 | 候选 LOD0 的关系 |\n|---|---|---|---|\n%s" % ("各对的类别与第一把相同" if samepat else "见 tk-check.json（类别有差别）", "\n".join(clear)),
       "LODCLEAR": "与 LOD0 的类别全部相同" if not lodbad else "有差别：" + "；".join(lodbad[:8]) + "（只报告）", "LABELS": "检查器列表为空" if not CHK["labelsWithin8cm"] else str(CHK["labelsWithin8cm"]),
       "ISLANDS": str(CHK["uvAtlas"]["islands"]), "DENS": "%.2f" % BLD["uvLayout"]["densityPxPerCm"], "DENSMED": "%.1f–%.1f" % (dens[0], dens[-1]), "COVER": "%.0f%%" % (100 * CHK["uvAtlas"]["coveredFraction"]),
       "MIRROR": str(sum(r["uvMirroredTriangles"] for r in F.values())), "COLLAPSE": str(sum(r["uvCollapsedTriangles"] for r in F.values())),
       "LODDEV": "；".join("%s LOD%d %.2f cm" % (k[0], k[1], max(v)) for k, v in sorted(dev.items())),
       "CTX": "DETAIL03 P1 %d 件、P2 %d 件、P3 %d 件和检修泵主项 %d 件用各自包里的 LOD0 和图集数值显示，其余是批次原件" % tuple(ni[k] for k in sorted(ni)), "METRICS": "\n".join(mt), "CLIENT": client, "WHEEL": wheel}
assert samepat
readme = open(os.path.join(HERE, "tk_README_service_tools.md"), encoding="utf-8").read()
for k, v in SUB.items():
    assert "@@%s@@" % k in readme, k
    readme = readme.replace("@@%s@@" % k, v)
assert "@@" not in readme, readme[readme.index("@@"):][:60]
# ---------------------------------------------------------------- binding, mapping, manifest
fsha = {k: sha(v) for k, v in FILES.items()}
binding = {"schema": "tk-binding/1", "task": "MAIN595 service tools", "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/" + C.CONTRACT, "sha256": consha},
           "import": "three LODs per part, import normals (keep), tangents from UV0 (MikkTSpace recompute or the FBX ones), UV1 = SourceProjection, no collision, no material creation; model transform equals the batch part - shafts and heads keep the ship origin, rings their own: never recentre",
           "slot": {"name": REF[MAIN[0]]["slots"][0], "note": "the FBX slot keeps the original slot name; bind the private instance on the new meshes only"},
           "privateInstance": {C.MI["main"]: {"parentSuggestedByContract": "M_C03_Exterior", "BaseColor": C.TEXNAME + "_BC", "ORM": C.TEXNAME + "_ORM", "normal": None, "emission": None, "twoSided": False, "blendMode": "opaque",
                                              "ambientOcclusion": "ORM red, the tool's own occlusion only, stored = 0.30 + 0.70 * baked; optional"}},
           "textures": {C.TEXNAME + "_BC": {"file": "textures/%s_BC.png" % C.TEXNAME, "sha256": texsha["BC"], "settings": "sRGB / Default", "size": C.ATLAS}, C.TEXNAME + "_ORM": {"file": "textures/%s_ORM.png" % C.TEXNAME, "sha256": texsha["ORM"], "settings": "linear / Masks, R AO G roughness B metallic", "size": C.ATLAS},
                        "sharedUv": "the four tools use the same UV islands"},
           "parts": {}, "backup": {"parts": BACK, "status": "stopped after one attempt: no normal-view gain; no handwheel mesh, UV or texture is delivered; the handwheel stays as installed"},
           "rollback": "point each of the twelve components back to its nativeAsset with slot %s; delete the private meshes, %s and the two %s_* textures; no shared asset was edited" % (REF[MAIN[0]]["slots"][0], C.MI["main"], C.TEXNAME),
           "flags": {"installed": False, "unrealVerified": False, "gpuVerified": False}}
mp = io.StringIO(); wr_ = csv.writer(mp, lineterminator="\n"); wr_.writerow(["sourceId", "part", "name", "tool", "role", "originalSlot", "originalTriangles", "nativeAsset", "originUeCm", "lod", "fbx", "triangles", "sha256"])
for ti, tool in enumerate(C.TOOLS):
    for p in tool:
        b = BLD["parts"][p]; lods = []
        for l in range(3):
            n = b["lods"]["LOD%d" % l]["name"]; k = "fbx/%s.fbx" % n; lods.append({"lod": l, "file": k, "sha256": fsha[k], "triangles": b["lods"]["LOD%d" % l]["triangles"]})
            wr_.writerow([REF[p]["sourceId"], p, REF[p]["name"], ti + 1, b["role"], REF[p]["slots"][0], REF[p]["triangles"], REF[p]["nativeAsset"], json.dumps(REF[p]["origin"]), l, k, lods[-1]["triangles"], fsha[k]])
        binding["parts"][p] = {"sourceId": REF[p]["sourceId"], "name": REF[p]["name"], "tool": ti + 1, "role": b["role"], "nativeAsset": REF[p]["nativeAsset"], "nativeSHA256": REF[p]["nativeSHA256"], "nativeFileSameAsContract": native[p] == REF[p]["nativeSHA256"],
                               "slot": REF[p]["slots"][0], "originUeCm": REF[p]["origin"], "lods": lods, "binding": REF[p]["binding"], "collision": "none (as the original)"}
manifest = {"package": "ART-K01-03-service-tools-v1/candidate-p0", "task": "MAIN595 (Claude): four wall service tools (12 parts), three LODs each, one 1024 BC / ORM pair; backup handwheel material stopped (no gain)",
            "attempts": {"main": "2 of 2 used, attempt 2 delivered (same geometry, retuned zones)", "backup": "1 of 2 used, stopped: no normal-view gain"}, "artRequestsTask": task, "artRequestsTopAtFreeze": top, "artRequestsSha256": sha(AR),
            "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/" + C.CONTRACT, "sha256": consha}, "sourceDirectory": "ART-K01-03-service-tools-v1/source-p0", "sourceSha256": {n: sha(os.path.join(HERE, n)) for n in SRCN},
            "batchSource": {os.path.relpath(f, GAME).replace("\\", "/"): h for f, h in srcsha.items()}, "triangles": CHK["triangles"], "check": {"pass": CHK["pass"], "failures": CHK["failures"]}, "pivotControl": PIV["pass"],
            "attemptLuminance": attempts, "metrics": MET, "ordinaryCaptureIndex": {"path": "Starship-Unreal-Lab/Automation/Evidence/Workbay594/originals-for-claude.json", "sha256": MET["ordinaryCapture"]["indexSha256"], "use": "read in place, by hash; not copied, not edited"},
            "flags": {"installed": False, "unrealVerified": False, "gpuVerified": False}, "notTouched": "Unreal assets, engineering source, Unity, saves, shared materials, installed boards / clips / cabinets / pump and every frozen package"}
print("PACKAGE files", len(FILES) + 4, "+ FILELIST / SHA256SUMS |", SUB["M_REAR"], "|", SUB["M_BOARD"], "|", wheel, "| attempts", attempts)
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

# ART-GP-006 MAIN-173 closeout (Claude): metadata-only revisions of the two haven packages, no geometry touched.
#   ART-GP-006A-haven-near-r4  = r3 files + manifest / README: the FBX socket node is the ONE orientation authority for the berth-07
#                                text (manifest facing values are derived check values), text-face size / safe area / occlusion data,
#                                two independent socket read-backs; the closeout scripts added to source/scripts
#   ART-GP-006B-haven-ring-r3  = r2 files + manifest / README: companionSlices split into the install dependency (006A-r4 in this
#                                staging, its real manifest SHA) and the read-only visual baseline (006A-r1); combined evidence path
# Run after socket_check.py / socket_readback_blender.py / text_faces.py, before combined_check_r4.py and finalize_closeout.py.
# Usage: python assemble_closeout.py <closeout root> <gameplay-art dir>
import sys, os, json, glob, hashlib, shutil, datetime
R, GA = sys.argv[1:3]; ST = os.path.join(R, "staging"); A = os.path.join(ST, "ART-GP-006A-haven-r4"); B = os.path.join(ST, "ART-GP-006B-haven-ring-r3")
A3 = os.path.join(GA, "ART-GP-006-main172-fix", "staging", "ART-GP-006A-haven-r3"); B2 = os.path.join(GA, "ART-GP-006-hullfix-main171", "staging", "ART-GP-006B-haven-ring-r2")
A1 = os.path.join(GA, "ART-GP-006A-haven", "staging")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
NOW = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
def sums(pkg):
    files = sorted(f for f in glob.glob(os.path.join(pkg, "**", "*"), recursive=True) if os.path.isfile(f) and not f.endswith("SHA256SUMS.txt"))
    open(os.path.join(pkg, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), os.path.relpath(f, pkg).replace("\\", "/")) for f in files))
def note(pkg, text):
    p = os.path.join(pkg, "README.md"); body = open(p, encoding="utf-8").read(); head, rest = body.split("\n", 1)
    open(p, "w", encoding="utf-8").write(head + "\n\n" + text.strip() + "\n" + rest)
for f in ("socket_readback_blender.py", "text_faces.py", "combined_check_r4.py", "assemble_closeout.py", "finalize_closeout.py"):
    if os.path.exists(os.path.join(R, "source", f)): shutil.copy2(os.path.join(R, "source", f), os.path.join(A, "source", "scripts", f))
for f in ("combined_check_r4.py", "assemble_closeout.py", "finalize_closeout.py"):
    if os.path.exists(os.path.join(R, "source", f)): shutil.copy2(os.path.join(R, "source", f), os.path.join(B, "source", "scripts", f))
# ---------------------------------------------------------------- 006A r4
ma = json.load(open(os.path.join(A, "manifest.json"), encoding="utf-8"))
assert ma["deliveryId"] == "ART-GP-006A-haven-near-r3" and sha(os.path.join(A, "manifest.json")) == sha(os.path.join(A3, "manifest.json")), "A must start from the r3 manifest"
RAW = json.load(open(os.path.join(A, "data", "socket-readback-raw-r4.json"), encoding="utf-8")); BLD = json.load(open(os.path.join(A, "data", "socket-readback-blender-r4.json"), encoding="utf-8"))
TF = json.load(open(os.path.join(A, "data", "berth07-text-faces.json"), encoding="utf-8")); assert RAW["passed"] and BLD["passed"]
ma["deliveryId"] = "ART-GP-006A-haven-near-r4"; ma["generated"] = NOW
ma["statusNote"] = ("MAIN-173 closeout, metadata and evidence only: the FBX socket node is the single orientation authority of the berth-07 text faces "
                    "(manifest facing values are derived from it), text-face size / safe area / occlusion boundary added, two independent socket read-backs; "
                    "FBX, review OBJ, collision proposals, previews byte-identical to r3; NOT installed")
ma["supersedes"] = {"deliveryId": "ART-GP-006A-haven-near-r3", "path": "artifacts/gameplay-art/ART-GP-006-main172-fix/staging/ART-GP-006A-haven-r3", "manifestSha256": sha(os.path.join(A3, "manifest.json"))}
part = next(p for p in ma["parts"] if p["id"] == "SM_AGP006_Haven_Berth07Marker")
part["socketConvention"] = ("ORIENTATION AUTHORITY = the FBX socket node. Each SOCKET_* is a child of the mesh model; its local +X is the outward normal of the "
                            "visible board side and the reading direction's facing, +Z is up. facingSite / facingUe below are derived from that node by the "
                            "ART-GP-005/006 convention and only serve as check values; they agree with it (read-backs: data/socket-readback-raw-r4.json, "
                            "data/socket-readback-blender-r4.json). Text is drawn on the +X side only, depth-tested; no two-sided text, no depth-test override, no extra board.")
part["textFacesFile"] = "data/berth07-text-faces.json"
for name, sk in part["sockets"].items():
    f = TF["faces"][name]
    sk["orientationAuthority"] = "fbx-socket-node"; sk["facingDerivedFromFbx"] = True
    sk["textFace"] = {"faceRectSiteM": f["faceRectSiteM"], "sizeM": f["faceSizeM"], "sizeUeCm": f["faceSizeUeCm"], "widthAxisUe": f["widthAxisUe"], "heightAxisUe": [0.0, 0.0, 1.0],
                      "socketAtFaceCentre": f["socketAtFaceCentre"], "socketInFrontOfFaceM": f["socketInFrontOfFaceM"], "suggestedTextAreaM": f["suggestedTextAreaM"],
                      "frontClearDepthM": "nothing of 006A / 006B within 400 m along the normal" if f["frontClearDepthM"]["min"] is None else f["frontClearDepthM"]["min"],
                      "occlusionBoundary": f["protectedEnvelopeSightLimit"] or "no occluder found: all side-rear / opposite-corridor viewpoints see the whole safe area (006A + 006B LOD0 + protected envelope)"}
ma["checks"]["sockets"]["closeoutReadBack"] = {"raw": {"file": "data/socket-readback-raw-r4.json", "passed": RAW["passed"]},
                                              "blenderImporter": {"file": "data/socket-readback-blender-r4.json", "passed": BLD["passed"]},
                                              "method": "same check by two independent readers: socket +X vs the board face normal in the same space; UE position / facing by the convention vs manifest"}
ma["checks"]["textFaces"] = {"file": "data/berth07-text-faces.json", "scope": "CPU ray casts against 006A + 006B LOD0 triangles and the protected original-assembly envelope; not engine rendering"}
ma["sourceFiles"] = [{"file": os.path.relpath(f, A).replace("\\", "/"), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(A, "source", "**", "*"), recursive=True)) if os.path.isfile(f)]
json.dump(ma, open(os.path.join(A, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
fa = TF["faces"]["SOCKET_Berth07Board_PosY"]; lim = fa["protectedEnvelopeSightLimit"]
note(A, """
> **r4（MAIN-173 收尾，只改元数据和证据）**：
> - **唯一朝向来源 = FBX 挂点节点**：局部 +X 为可见牌面的外法线，也就是文字正面；+Z 向上。manifest 里的 `facingSite` / `facingUe` 由该节点按约定换算，只作核对值，不是第二套定义。r3 中“工程用任一个都可以”的说法作废。文字只在 +X 一侧绘制，开启深度测试；不用双面字、不关深度测试、不加叠牌。
> - **两路独立回读**：
>   - 原始二进制解析：`data/socket-readback-raw-r4.json`；
>   - Blender 自带 FBX 导入器：`data/socket-readback-blender-r4.json`。
>   - 两路结果都是 PosY 挂点 +X = 牌面法线 → UE +X，NegY → UE −X，+Z 向上，位置与 manifest 的差 < 0.01 cm。
> - **文字安装面**（`data/berth07-text-faces.json`，manifest 中各挂点的 `textFace`）：
>   - 每块牌面 18 × 2.8 m（UE 1800 × 280 cm，宽度沿 UE Y、高度沿 UE Z），挂点在牌面中心前 2 cm；
>   - 建议文字区四边内缩 0.15 m，即 17.7 × 2.5 m。
> - **遮挡边界**：
>   - 006A + 006B 的全部 LOD0 三角，在两块牌的法线方向 400 m 内都没有遮挡；进近线、门点、侧后各视点也都不被它们挡住；
>   - 唯一的限制来自原机库保护包络（本包没有原机库几何，按包络计算，是保守值）。PosY 牌要越过包络完整可见，需要 %s（y = 300 时 z ≥ %.1f，y = 150 时 z ≥ %.1f）；进近线上 z = 0 时，y < %.0f m 会被包络部分遮住；
>   - NegY 牌从反向旧通道和侧后各视点都完整可见。
>   - 以上都是 CPU 射线检查，不是引擎画面。
> - **不变**：FBX、复核 OBJ、碰撞建议、预览图与 r3 逐字节相同；只改了 manifest、README，新增上面 3 份数据，以及 `source/scripts/` 下的收尾脚本。
""" % (lim["rule"].replace("a viewpoint at (y, z) on the board's side sees the whole board over the envelope when ", ""), lim["example"]["y300"], lim["example"]["y150"],
       lim["boardBottomEdge"][0] + lim["boardBottomEdge"][1] * (lim["envelopeTopFrontEdge"][0] - lim["boardBottomEdge"][0]) / (lim["boardBottomEdge"][1] - lim["envelopeTopFrontEdge"][1])))
sums(A); SA = sha(os.path.join(A, "manifest.json"))
# ---------------------------------------------------------------- 006B r3
mb = json.load(open(os.path.join(B, "manifest.json"), encoding="utf-8"))
assert mb["deliveryId"] == "ART-GP-006B-haven-ring-r2" and sha(os.path.join(B, "manifest.json")) == sha(os.path.join(B2, "manifest.json")), "B must start from the r2 manifest"
mb["deliveryId"] = "ART-GP-006B-haven-ring-r3"; mb["generated"] = NOW
mb["statusNote"] = ("MAIN-173 closeout, metadata only: companionSlices split into the install dependency (006A-r4 next to it in this staging) and the read-only "
                    "visual baseline (006A-r1); combined 006A-r4 x 006B-r3 evidence; every other file byte-identical to r2; NOT installed")
mb["supersedes"] = {"deliveryId": "ART-GP-006B-haven-ring-r2", "path": "artifacts/gameplay-art/ART-GP-006-hullfix-main171/staging/ART-GP-006B-haven-ring-r2", "manifestSha256": sha(os.path.join(B2, "manifest.json"))}
mb["companionSlices"] = [
    {"role": "installDependency", "deliveryId": ma["deliveryId"], "path": "../ART-GP-006A-haven-r4", "manifestSha256": SA,
     "relation": "same site and frame; install together with this package - the combined clearance / intersection / proposal-overlap evidence is for exactly this pair",
     "combinedEvidence": "../evidence/combined-006A-r4-006B-r3.json"},
    {"role": "visualBaselineReadOnly", "deliveryId": "ART-GP-006A-haven-near-r1", "path": "../../../ART-GP-006A-haven/staging", "manifestSha256": sha(os.path.join(A1, "manifest.json")),
     "relation": "read-only visual comparison source used when 006B was modelled (its render meshes are byte-identical to r4); NOT an install dependency, its collision proposals are superseded"}]
mb["companionNote"] = "the earlier single entry (006A-r1, 'read-only context and cross-slice checks') is replaced by the two roles above; install only with the installDependency"
mb["checks"]["combinedWith006A"] = {"file": "../evidence/combined-006A-r4-006B-r3.json", "pair": [ma["deliveryId"], mb["deliveryId"]],
                                    "note": "evidence file sits next to the two packages; its SHA-256 is in ../SHA256SUMS.txt and ../install-set.json (it records this manifest's SHA, so it cannot be listed here)"}
mb["sourceFiles"] = [{"file": os.path.relpath(f, B).replace("\\", "/"), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(B, "source", "**", "*"), recursive=True)) if os.path.isfile(f)]
json.dump(mb, open(os.path.join(B, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
note(B, """
> **r3（MAIN-173 收尾，只改元数据）**：
> - `companionSlices` 拆成两项，分别标明用途：
>   - **本轮实际安装依赖**：`ART-GP-006A-haven-near-r4`，相对路径 `../ART-GP-006A-haven-r4`（同一 staging 内），manifest SHA-256 `%s`；
>   - **旧版视觉对照来源（只读）**：`ART-GP-006A-haven-near-r1`，路径 `../../../ART-GP-006A-haven/staging`。006B 建模时参照的是这一版，它的可见网格与 r4 相同。它不是安装依赖，其碰撞建议已被替换。
> - 新 A + 新 B 的组合证据：`../evidence/combined-006A-r4-006B-r3.json`，含相交、三维最小距离、全部形状碰撞建议的重叠、合并后的保留区和离港扫掠。
> - 其余文件与 r2 逐字节相同，没有重新导出 FBX。
""" % SA)
sums(B)
print("ASSEMBLE_CLOSEOUT_OK", ma["deliveryId"], SA, mb["deliveryId"], sha(os.path.join(B, "manifest.json")))

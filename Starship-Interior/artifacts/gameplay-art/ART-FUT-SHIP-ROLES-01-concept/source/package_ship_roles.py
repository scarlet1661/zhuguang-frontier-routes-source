# ART-FUT-SHIP-ROLES-01 (Claude): package the role-silhouette concept - boards, data, history, sources, README - with a concept-only
# manifest and full dependency hashes. Nothing installable. Refuses to run on a sealed staging.
# Usage: python package_ship_roles.py <batch dir> <game root> <font ttf>
import sys; sys.dont_write_bytecode = True
import os, json, glob, shutil, hashlib, datetime
B, ROOT, FONT = sys.argv[1:4]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging sealed - make r2 instead"
GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art"); SC = os.path.join(ROOT, "Starship-Interior", "artifacts", "ship-concepts")
GP7 = os.path.join(GA, "ART-GP-007-interceptor-concept", "staging")
assert sha(os.path.join(B, "source", "gp007_common.py")) == sha(os.path.join(GP7, "source", "gp007_common.py")), "gp007_common.py copy differs from GP-007"
for sub in ("boards", "data", "history/v1", "source"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(W, "out", "boards", "*.png")): shutil.copy2(f, os.path.join(ST, "boards", os.path.basename(f)))
for f in glob.glob(os.path.join(W, "out", "data", "*.json")): shutil.copy2(f, os.path.join(ST, "data", os.path.basename(f)))
for f in glob.glob(os.path.join(W, "history", "v1", "*")): shutil.copy2(f, os.path.join(ST, "history", "v1", os.path.basename(f)))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
shutil.copy2(os.path.join(W, "README.md"), os.path.join(ST, "README.md"))
def dep(p): return sha(p)
deps = {"design (read)": {"Starship-Unreal-Lab/Docs/ArtRequests.md": dep(os.path.join(ROOT, "Starship-Unreal-Lab", "Docs", "ArtRequests.md")),
                          "Starship-Unreal-Lab/Docs/总体策划.md": dep(os.path.join(ROOT, "Starship-Unreal-Lab", "Docs", "总体策划.md")),
                          "Starship-Interior/artifacts/ship-class-proposal/飞船分级策划提案.md": dep(os.path.join(ROOT, "Starship-Interior", "artifacts", "ship-class-proposal", "飞船分级策划提案.md"))},
        "K-01 triangles (read-only dump made for ART-FUT-TRANSIT-01, same as GP-007)": {
            "ART-FUT-TRANSIT-01-concept/work/k01_tris.npz": dep(os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work", "k01_tris.npz")),
            "ART-FUT-TRANSIT-01-concept/work/k01.json": dep(os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work", "k01.json")),
            "ART-FUT-TRANSIT-01-concept/staging/SHA256SUMS.txt": dep(os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "staging", "SHA256SUMS.txt"))},
        "雪鸮 C-03 v2.1 / 雨燕 S-02 v1 (read-only; dumps stay in the batch work/ folder, not shipped)": {
            "ship-concepts/snowowl-c03-v2/work/snowowl-c03-v2.1.blend": dep(os.path.join(SC, "snowowl-c03-v2", "work", "snowowl-c03-v2.1.blend")),
            "ship-concepts/snowowl-c03-v2/SHA256SUMS.txt": dep(os.path.join(SC, "snowowl-c03-v2", "SHA256SUMS.txt")),
            "ship-concepts/swift-s02/work/swift-s02.blend": dep(os.path.join(SC, "swift-s02", "work", "swift-s02.blend")),
            "ship-concepts/swift-s02/SHA256SUMS.txt": dep(os.path.join(SC, "swift-s02", "SHA256SUMS.txt")),
            "work/c03v21_tris.npz (collection C03v2 used)": dep(os.path.join(W, "c03v21_tris.npz")), "work/c03v21.json": dep(os.path.join(W, "c03v21.json")),
            "work/s02_tris.npz (collection S02 used)": dep(os.path.join(W, "s02_tris.npz")), "work/s02.json": dep(os.path.join(W, "s02.json"))},
        "GP-007 interceptor + rasteriser (source/gp007_common.py is a byte-identical copy)": {
            "ART-GP-007-interceptor-concept/staging/source/gp007_common.py": dep(os.path.join(GP7, "source", "gp007_common.py")),
            "ART-GP-007-interceptor-concept/staging/SHA256SUMS.txt": dep(os.path.join(GP7, "SHA256SUMS.txt"))},
        "font (board text only, not shipped)": {os.path.basename(FONT): dep(FONT)}}
SR = json.load(open(os.path.join(ST, "data", "ship-roles.json"), encoding="utf-8")); RD = json.load(open(os.path.join(ST, "data", "readability.json"), encoding="utf-8"))
PURPOSE = {"boards/SHIP-ROLES-light-lineup.png": "轻型船族同比例三视对照（1 m = 14 px，船头对齐）", "boards/SHIP-ROLES-readability.png": "同距离像素阶梯与 64 px 两两差异检查",
           "boards/SHIP-SHRIKE-role.png": "伯劳职责板：防护分区、挂点包络、可维护设备", "boards/SHIP-ALBATROSS-role.png": "信天翁职责板：传感 / 观测布局、传感阵与采样臂扫掠",
           "boards/SHIP-STORK-EGRET-proposals.png": "鹳工具模块提案、白鹭分区与流线提案", "data/ship-roles.json": "规格汇总", "data/readability.json": "可辨度全部数值",
           "data/role-boards-info.json": "职责板尺寸与信天翁扫掠间距", "history/v1/": "第一版模型与两张板（失败记录）"}
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-SHIP-ROLES-01-concept", "status": "概念：伯劳 / 信天翁（等合同 / 测绘小样）、鹳 / 白鹭（远期储备），等待 Codex 验收",
       "conceptOnly": True, "installable": False, "unrealVerified": False, "runtimeKeys": None,
       "scope": "same-scale role silhouettes and role boards for the ArtRequests ship rows that allow concept work now; proportion study models only - no mesh, collision, socket, LOD, material or effect; nothing frozen",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependencies": deps,
       "ships": [{"key": k, "name": v["name"], "idSuggestion": v["idSuggestion"], "class": v["class"], "role": v["role"], "artRequestsPriority": v["artRequests"]["priority"]} for k, v in SR["ships"].items()],
       "proportionModels": SR["proportionModels"], "notInThisPackage": SR["notInThisPackage"],
       "readability": {"note": RD["note"], "allPass": RD["allPass"], "failed": SR["readability"]["failed"]},
       "purpose": PURPOSE, "files": sorted(rel(f) for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f)),
       "failures": ["v1 albatross (30.4 m, flank arrays stowed along the flanks, 12.3 m wide) read like 雪鸮 C-03 at the same scale (side 0.294 / top 0.263 below baselines 0.330 / 0.308) - lengthened to 34.4 m, arrays moved high and stowed flat on the back (6.2 m wide): now 0.351 / 0.428",
                    "v1 shrike front (plain chamfered box bow) matched 雪鸮 after length normalisation (0.243 < 0.269) - bow became a raised centre with drooping shoulder armour ('Λ' front): now 0.329",
                    "shrike side vs 雨燕 at the same scale is still 0.326 against the 0.330 baseline (K-01 / C-03 pair) - reported as not passed, not tuned further",
                    "board layout: wrapped dimension line, cramped readability table with 2-decimal values hiding the failing margin, three overlapping / misplaced callouts - fixed; v1 boards and model source in history/v1/"],
       "notVerified": ["any in-engine look (AA, starfield, lighting, motion)", "all sizes, hardpoints, firing arcs, array / arm mechanisms, gear, cargo, crew, berths - not frozen",
                       "whether the STORK cradle can hold a light ship; EGRET walkway widths and doors", "SHRIKE shoulder-armour landing clearance"]}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_SHIP_ROLES_OK", len(allf))

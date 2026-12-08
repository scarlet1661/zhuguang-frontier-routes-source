# ART-GP-007 (Claude): manifest.json for the concept pack - concept-only flag, every file's role, and the dependencies with FULL SHA-256
# (MAIN-182 asked concept packs for a manifest / schema and exact dependency hashes). Written into work/out before assembling.
# Usage: python gp007_manifest.py <batch root> <k01_tris.npz> <k01.json> <KestrelExterior.blend> <TRANSIT-01 staging> <NAV-01 r2 source dir>
import sys, os, json, glob, hashlib, datetime
R, NPZ, JS, BLEND, TST, NAVSRC = sys.argv[1:7]; W = os.path.join(R, "work", "out")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
ROLE = [("boards/GP007-silhouette.png", "board", "截击艇与 K-01 同比例侧 / 顶 / 前视和 3/4 视图"), ("boards/GP007-id-chart.png", "board", "像素尺寸阶梯、部件位置、目标标记"),
        ("boards/GP007-weapon-damage.png", "board", "K-01 炮塔候选与遮挡方位图、对手武器与外观三态、组件故障图标矩阵"),
        ("data/gp007-spec.json", "data", "设计规则汇总（无射程 / 血量 / 伤害 / 射速数值）"), ("data/turret-occlusion.json", "data", "炮塔候选每 2° 方位遮挡仰角"),
        ("data/id-ladder.json", "data", "像素尺寸对应的示例距离（可见尺寸，不是射程）"), ("data/silhouette.json", "data", "截击艇边界与 K-01 尺寸"),
        ("icons/icons.json", "icon-index", "26 个 HUD 图标的含义、语义色、SHA"), ("README.md", "doc", "中文说明、来源与许可、未验证项")]
items = [{"path": p, "role": r, "about": a} for p, r, a in ROLE]
items += [{"path": "icons/%s/%s" % (px, os.path.basename(f)), "role": "icon", "about": "HUD line icon %s px (white, tinted at runtime)" % px}
          for px in ("64", "48") for f in sorted(glob.glob(os.path.join(W, "icons", px, "*.png")))]
items += [{"path": "source/" + os.path.basename(f), "role": "source", "about": "editable generator"} for f in sorted(glob.glob(os.path.join(R, "source", "*.py")))]
M = {"schema": "claude-concept-manifest/1", "batch": "ART-GP-007-interceptor-concept", "revision": "r1", "date": datetime.date.today().isoformat(),
     "conceptOnly": True, "unrealVerified": False, "gpuUsed": False, "installable": False,
     "scope": "one opponent interceptor silhouette + identification chart; one minimal weapon / damage set; K-01 turret display envelope candidates",
     "runtime": {"stage": 4, "implemented": False, "runtimeKeys": None, "note": "target-marker and component-state keys are proposals; no runtimePhase binding"},
     "noNumbers": ["range", "hit points", "damage", "rate of fire"],
     "frozenBy": "Codex", "needsBeforeProduction": ["size sample", "firing arc", "weapon socket / muzzle", "target collision", "damage-state count and component mapping", "VFX budget",
                                                     "K-01 turret position / stow depth / power / door clearance", "runtime state keys"],
     "dependencies": [
      {"id": "k01-dump-npz", "path": "Starship-Interior/artifacts/gameplay-art/ART-FUT-TRANSIT-01-concept/work/k01_tris.npz", "sha256": sha(NPZ), "use": "K-01 triangles (export collections only)"},
      {"id": "k01-dump-json", "path": "Starship-Interior/artifacts/gameplay-art/ART-FUT-TRANSIT-01-concept/work/k01.json", "sha256": sha(JS), "use": "per-object triangle counts / collections"},
      {"id": "k01-blend", "path": "Starship-Unity-Lab/ArtSource/Exterior/KestrelExterior.blend", "sha256": sha(BLEND), "use": "origin of the dump (read-only, never saved)"},
      {"id": "transit01-r1", "path": "Starship-Interior/artifacts/gameplay-art/ART-FUT-TRANSIT-01-concept/staging/SHA256SUMS.txt", "sha256": sha(os.path.join(TST, "SHA256SUMS.txt")),
       "use": "dump_k01.py lives in this delivered pack; JC-A pod candidate drawn for reference"},
      {"id": "nav01-r2-nav_icons", "path": "Starship-Interior/artifacts/gameplay-art/ART-FUT-NAV-01-concept-r2/source/nav_icons.py", "sha256": sha(os.path.join(NAVSRC, "nav_icons.py")), "use": "icon drawing helper adapted (G class)"},
      {"id": "nav01-r2-package_batch", "path": "Starship-Interior/artifacts/gameplay-art/ART-FUT-NAV-01-concept-r2/source/package_batch.py", "sha256": sha(os.path.join(NAVSRC, "package_batch.py")),
       "use": "copied byte-identical as source/package_batch.py"}],
     "items": items, "hashes": "FILELIST.json / SHA256SUMS.txt (this manifest is covered by both)"}
json.dump(M, open(os.path.join(W, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("MANIFEST_OK", len(items), len(M["dependencies"]))

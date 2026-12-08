# ART-GP-006 hull fix (Claude, MAIN-171): assemble the repair staging. Baselines are read-only and stay where they are.
#   r4-concept/            only the regenerated proposal files of the affected sites (haven / relay / meadow / mine) + unchanged.json
#                          listing every other r4 file with its baseline SHA-256 (青禾 agri was already exact: not touched)
#   ART-GP-006A-haven-r2/  complete package: baseline files copied unchanged (FBX, review OBJ, previews, boards, ...) except the
#   ART-GP-006B-haven-ring-r2/  collision proposals (.json / .obj), build.json collisionMap, the source .blend (Collision
#                          collection), the generator scripts and check json; new manifest.json + SHA256SUMS.txt, self-consistent
#   verification/          diagnose-before, identity, (verify-after written by verify_hullfix.py), Codex's original reports
#   source/                the hull-fix scripts
# Usage: python assemble_hullfix.py <hullfix root> <artifacts dir> <unreal lab root>
import sys, os, json, glob, shutil, hashlib, datetime
H, ART, LAB = sys.argv[1:4]; ST = os.path.join(H, "staging"); W = os.path.join(H, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def cp(src, dst): os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
# ---- r4 concept delta
R4 = os.path.join(ART, "stellar-concepts-main165-r4"); D = os.path.join(ST, "r4-concept", "data"); changed = []
for s in ("haven_city", "relay", "meadow"):
    for f in ("proxies_%s.json" % s, "%s_proxies.obj" % s, "%s_collision-map.json" % s): cp(os.path.join(W, "r4", "stations", f), os.path.join(D, f)); changed.append("data/" + f)
cp(os.path.join(W, "r4", "stations", "stations.json"), os.path.join(D, "stations.json")); changed.append("data/stations.json")
for f in ("proxies_mine.json", "mine_proxies.obj", "mine_collision-map.json"): cp(os.path.join(W, "r4", "ports", f), os.path.join(D, f)); changed.append("data/" + f)
base = {}
for ln in open(os.path.join(R4, "SHA256SUMS.txt"), encoding="utf-8"):
    h, p = ln.rstrip("\n").split("  ", 1); base[p] = h
json.dump({"baseline": "artifacts/stellar-concepts-main165-r4 (b756035, 51 files)", "replacedHere": {p: {"baselineSha256": base[p], "newSha256": sha(os.path.join(ST, "r4-concept", p))} for p in changed},
           "unchangedStillValid": {p: h for p, h in base.items() if p not in changed},
           "note": "files not replaced keep their baseline bytes (render meshes, terrain surfaces, 青禾 proposals, scripts). Verified identical by verification/identity.json where regenerated."},
          open(os.path.join(ST, "r4-concept", "unchanged.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ---- 006A / 006B complete r2 packages
CTP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"); HOP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "production-handoff.json")
for tag, base_dir, new_dir, blend, new_id, chk in (("006A", "ART-GP-006A-haven", "ART-GP-006A-haven-r2", "ART-GP-006A_haven_near.blend", "ART-GP-006A-haven-near-r2", "check-006a.json"),
                                                  ("006B", "ART-GP-006B-haven-ring", "ART-GP-006B-haven-ring-r2", "ART-GP-006B_haven_ring.blend", "ART-GP-006B-haven-ring-r2", "check-006b.json")):
    B = os.path.join(ART, "gameplay-art", base_dir, "staging"); N = os.path.join(ST, new_dir); S = os.path.join(W, tag + "-stage")
    for f in glob.glob(os.path.join(B, "**", "*"), recursive=True):
        if os.path.isfile(f) and not f.endswith("SHA256SUMS.txt"): cp(f, os.path.join(N, os.path.relpath(f, B)))
    for f in ("data/collision_proposals.json", "data/collision_proposals.obj"): cp(os.path.join(S, f), os.path.join(N, f))
    cp(os.path.join(S, "source", blend), os.path.join(N, "source", blend))
    for f in ("exact_hull.py", "proxy_tools.py", "build_haven.py" if tag == "006A" else "build_haven_ring.py", "verify_hullfix.py", "identity_check.py"): cp(os.path.join(H, "source", f), os.path.join(N, "source", "scripts", f))
    bb = json.load(open(os.path.join(B, "data", "build.json"), encoding="utf-8")); sb = json.load(open(os.path.join(S, "data", "build.json"), encoding="utf-8"))
    bb["collisionMap"] = sb["collisionMap"]; bb["hullFix"] = {"task": "MAIN-171", "change": "convex proposals rebuilt with an exact hull (exact_hull.py); full float64 numbers; hullFaces per convex row",
                                                              "pieces": "unchanged (FBX / review OBJ identical, see verification/identity.json of the hull-fix staging)"}
    json.dump(bb, open(os.path.join(N, "data", "build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists(os.path.join(N, "data", chk)): os.replace(os.path.join(N, "data", chk), os.path.join(N, "data", chk.replace(".json", "-r1-baseline.json")))   # keep the r1 report, rerun below
    print("ASSEMBLED", tag, sum(1 for _ in glob.glob(os.path.join(N, "**", "*"), recursive=True)))
for src, dst in ((os.path.join(W, "diagnose-before.json"), "verification/diagnose-before.json"), (os.path.join(W, "identity.json"), "verification/identity.json")): cp(src, os.path.join(ST, dst))
EV = os.path.join(LAB, "Automation", "Evidence", "ApproachFeedback-20261026")
for f in ("stellar-repair-review.json", "review-diagnostics.json"): cp(os.path.join(EV, f), os.path.join(ST, "verification", "codex-original", f))
for f in glob.glob(os.path.join(H, "source", "*")):
    if os.path.isfile(f): cp(f, os.path.join(ST, "source", os.path.basename(f)))
print("ASSEMBLE_OK")

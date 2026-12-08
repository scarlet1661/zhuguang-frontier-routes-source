# ART-GP-006 hull fix (Claude, MAIN-171): root-cause diagnosis of the convex-proposal residuals in the delivered baselines
# (b756035 r4 concept proposals + ART-GP-006A; 528afd5 ART-GP-006B). Read-only on the delivered files. For every convex proposal:
#   codexResidualM   - Codex's Review-StellarRepair metric: OBJ triangle vertices snapped to the declared points, outward face
#                      planes, max over declared points of (n.p - d)
#   delivered faces  - closure / Euler / exact count of declared points strictly outside a delivered face (exact predicates)
#   minHeightM       - thinnest delivered face (sliver: long edge, tiny height -> unstable plane)
#   exactHullOfDeclaredPoints - residual of an exact hull of the SAME rounded declared points: separates "4-decimal rounding" from
#                      "wrong face set from the float32 bmesh hull"
# Usage: python diagnose_before.py <artifacts dir> <out json>
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import exact_hull as eh
ART, OUTJ = sys.argv[1:3]
def groups(path):
    V, G, cur = [], {}, None
    for ln in open(path, encoding="utf-8"):
        w = ln.split()
        if not w: continue
        if w[0] == "o": cur = w[1]
        elif w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w[0] == "f": G.setdefault(cur, []).append([int(x) - 1 for x in w[1:4]])
    V = np.asarray(V); return {k: V[np.asarray(f)] for k, f in G.items()}
SETS = [("r4/haven", "stellar-concepts-main165-r4/data/proxies_haven_city.json", "stellar-concepts-main165-r4/data/haven_city_proxies.obj"),
        ("r4/relay", "stellar-concepts-main165-r4/data/proxies_relay.json", "stellar-concepts-main165-r4/data/relay_proxies.obj"),
        ("r4/meadow", "stellar-concepts-main165-r4/data/proxies_meadow.json", "stellar-concepts-main165-r4/data/meadow_proxies.obj"),
        ("r4/agri", "stellar-concepts-main165-r4/data/proxies_agri.json", "stellar-concepts-main165-r4/data/agri_proxies.obj"),
        ("r4/mine", "stellar-concepts-main165-r4/data/proxies_mine.json", "stellar-concepts-main165-r4/data/mine_proxies.obj"),
        ("006A", "gameplay-art/ART-GP-006A-haven/staging/data/collision_proposals.json", "gameplay-art/ART-GP-006A-haven/staging/data/collision_proposals.obj"),
        ("006B", "gameplay-art/ART-GP-006B-haven-ring/staging/data/collision_proposals.json", "gameplay-art/ART-GP-006B-haven-ring/staging/data/collision_proposals.obj")]
out = {"method": "see header", "sets": {}}
for label, js, ob in SETS:
    rows = json.load(open(os.path.join(ART, js))); G = groups(os.path.join(ART, ob)); res = []
    for r in rows:
        if r["shape"] != "convex": continue
        pts = np.asarray(r["pointsSiteM"], float); tri = G[r["id"]].reshape(-1, 3)
        dist = np.linalg.norm(tri[:, None, :] - pts[None, :, :], axis=2); idx = dist.argmin(1); snap = float(dist[np.arange(len(tri)), idx].max())
        F = idx.reshape(-1, 3); v = eh.verify(pts, F)
        P2, F2, st = eh.hull(pts); v2 = eh.verify(P2, F2, exact=False)
        res.append({"id": r["id"], "points": len(pts), "objToPointSnapM": snap, "codexResidualM": v["supportResidualM"], "deliveredFaces": len(F), "closed": v["closed"], "euler": v["euler"],
                    "exactOutsidePairs": v["exactOutsidePairs"], "degenerateFaces": v["degenerateFaces"], "minHeightM": v["minHeightM"],
                    "exactHullOfDeclaredPoints": {"faces": len(F2), "residualM": v2["supportResidualM"], "minHeightM": v2["minHeightM"]}})
    res.sort(key=lambda x: -x["codexResidualM"])
    out["sets"][label] = {"convex": len(res), "maxCodexResidualM": max([x["codexResidualM"] for x in res] or [0]), "withOutsidePoints": sum(1 for x in res if x["exactOutsidePairs"]),
                          "notClosed": sum(1 for x in res if not x["closed"]), "maxResidualExactHullSamePointsM": max([x["exactHullOfDeclaredPoints"]["residualM"] for x in res] or [0]), "proxies": res}
    s = out["sets"][label]; print("SET", label, {k: s[k] for k in ("convex", "maxCodexResidualM", "withOutsidePoints", "notClosed", "maxResidualExactHullSamePointsM")}, [(x["id"], round(x["codexResidualM"], 5), round(x["minHeightM"], 5)) for x in res[:3]])
json.dump(out, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

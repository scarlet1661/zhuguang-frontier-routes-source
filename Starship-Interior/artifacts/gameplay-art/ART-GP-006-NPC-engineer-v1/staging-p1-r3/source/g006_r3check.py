# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): r2 -> r3 skin repair check from two g006_r3dump.py dumps (numpy only, UE cm).
# 1 identity: vertices, triangles, edges, loops, UVs, face zone / shell, bone rest matrices, hierarchy and the pose matrices of every frame equal.
# 2 the numpy linear blend skinning equals Blender's armature modifier on the MAIN216 probe frame (both sources).
# 3 weights: where they changed (by region), at most 4 influences, normalised, limb weight left in the MAIN216 back region.
# 4 deformation on every frame of the three clips, every LOD: the MAIN216 probe edges, edge stretch and fold (dihedral increase over bind) in
#   the back region, on the changed area and on the whole mesh, r2 against r3.
# 5 envelope and foot slide with the definitions of g006_anim.py (horizontal radial extent, bounds, lowest point, planted boot-sole drift).
# Usage: python g006_r3check.py <dump_r2.npz> <dump_r3.npz> <r2 animation-bounds-footslide.json> <contract json> <out json>
import sys, json
import numpy as np
A, B = np.load(sys.argv[1]), np.load(sys.argv[2]); AN = json.load(open(sys.argv[3], encoding="utf-8")); CT = json.load(open(sys.argv[4], encoding="utf-8")); OUTP = sys.argv[5]
NB = list(A["bones"]); UEC = np.array([1.0, -1.0, 1.0]) * float(A["cmPerUnit"]); R = A["restM"]; Ri = np.linalg.inv(R); FPS = 30
CLIPS = ("engineer_idle", "engineer_walk", "engineer_wait"); SHELLS = ["body", "head", "boot_l", "boot_r", "glove_l", "glove_r", "belt", "collar", "pad_l", "pad_r"]
LIMB = [NB.index(n) for n in NB if n.startswith(("upperarm", "lowerarm", "thigh", "calf"))]
PROBE = {0: (5643, 5646), 1: (3478, 3480), 2: (570, 1904)}
def mx(x): return round(float(np.max(x)), 6)
def vshell(D, i):
    sh = np.full(len(D["v%d" % i]), -1); ps = D["polyStart%d" % i]; lv = D["loopV%d" % i]; s = D["shell%d" % i]; ends = np.r_[ps[1:], len(lv)]
    for f in range(len(ps)): sh[lv[ps[f]:ends[f]]] = s[f]
    return sh
def skin(P, W, Mi): M = (W @ Mi.reshape(len(NB), 16)).reshape(-1, 4, 4); return np.einsum("nij,nj->ni", M[:, :3, :3], P) + M[:, :3, 3]
def adjacency(tri):
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1); f = np.tile(np.arange(len(tri)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; i = np.where((e[1:] == e[:-1]).all(1))[0]; return e[i], f[i], f[i + 1]
def normals(X, tri): n = np.cross(X[tri[:, 1]] - X[tri[:, 0]], X[tri[:, 2]] - X[tri[:, 0]]); return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)
OUT = {"task": "MAIN216 E216-01", "units": "UE cm (x forward, y right, z up)", "identity": {}, "lbsCheck": {}, "weights": {}, "deformation": {}, "envelope": {}, "footSlide": {}}
# ---------------------------------------------------------------- 1 identity
idn = {}
for i in range(3):
    for k in ("v", "tri", "edge", "loopV", "polyStart", "uv", "zone", "shell"): idn["LOD%d.%s" % (i, k)] = bool(np.array_equal(A["%s%d" % (k, i)], B["%s%d" % (k, i)]))
for k in ("bones", "restM", "restTail", "boneParent", "armWorld", "modifiers", "actionDigest") + tuple(c + s for c in CLIPS for s in ("_frames", "_pose")): idn[k] = bool(np.array_equal(A[k], B[k]))
OUT["identity"] = {"items": idn, "allEqual": all(idn.values()), "actionDigest": json.loads(str(B["actionDigest"]))}
# ---------------------------------------------------------------- 2 numpy skinning = Blender
f27 = list(A["engineer_idle_frames"]).index(27); Mi27 = np.einsum("bij,bjk->bik", A["engineer_idle_pose"][f27], Ri)
for tag, D in (("r2", A), ("r3", B)):
    OUT["lbsCheck"][tag] = [mx(np.abs(skin(D["v%d" % i].astype(np.float64), D["w%d" % i].astype(np.float64), Mi27) - D["blendIdle27_v%d" % i]) * abs(UEC[0])) for i in range(3)]
# ---------------------------------------------------------------- 3..5 per LOD
H = {n: R[b][:3, 3] * UEC for b, n in enumerate(NB)}; T = {n: A["restTail"][b] * UEC for b, n in enumerate(NB)}
sh_ = H["upperarm_r"]; d_ = (T["upperarm_r"] - sh_) / np.linalg.norm(T["upperarm_r"] - sh_)
env = {c: {} for c in CLIPS}; boot_same = 0.0
for i in range(3):
    Pb = A["v%d" % i].astype(np.float64); P = Pb * UEC; W2 = A["w%d" % i].astype(np.float64); W3 = B["w%d" % i].astype(np.float64); sh = vshell(A, i); body = sh == 0
    ch = np.abs(W3 - W2).max(1) > 0; box = body & (P[:, 0] < -5) & (np.abs(P[:, 1]) < 12) & (P[:, 2] > 105) & (P[:, 2] < 142)
    rel = np.c_[P[:, 0], np.abs(P[:, 1]), P[:, 2]] - sh_; tt = rel @ d_; rr = np.linalg.norm(rel - tt[:, None] * d_, axis=1); tube = body & (rr <= 8) & (tt >= 6)
    regions = {"backDiagnosticRegion": box, "backOutsideRegion": body & ~box & (P[:, 0] < -5), "sideAndArmhole|x|<=5": body & (np.abs(P[:, 0]) <= 5), "front x>5": body & (P[:, 0] > 5)}
    wr = {"vertices": len(P), "bodyShellVertices": int(body.sum()), "changedVertices": int(ch.sum()), "changedOutsideBodyShell": int((ch & ~body).sum()),
          "changedZRangeCm": [round(float(P[ch, 2].min()), 2), round(float(P[ch, 2].max()), 2)], "upperArmTube": {"rule": "body shell within 8 cm of the upper-arm axis, >= 6 cm past the shoulder joint", "vertices": int(tube.sum()), "changed": int((ch & tube).sum()),
                           "changedFarthestAlongArmCm": round(float(tt[ch & tube].max()), 2) if (ch & tube).any() else None,
                           "maxAbsWeightChange": round(float(np.abs(W3 - W2)[ch & tube].max()), 4) if (ch & tube).any() else 0.0},
          "byRegion": {k: {"changed": int((ch & m).sum()), "maxAbsWeightChange": round(float(np.abs(W3 - W2)[ch & m].max()), 4) if (ch & m).any() else 0.0} for k, m in regions.items()},
          "maxInfluencesR3": int((W3 > 0).sum(1).max()), "weightSumAbsErrMaxR3": float(np.abs(W3.sum(1) - 1).max()),
          "backRegion": {"vertices": int(box.sum()), "limbWeightSumMaxR2": round(float(W2[box][:, LIMB].sum(1).max()), 6), "limbWeightSumMaxR3": float(W3[box][:, LIMB].sum(1).max()),
                         "bonesUsedR3": sorted({NB[b] for b in np.nonzero(W3[box].max(0) > 0)[0]})}}
    OUT["weights"]["LOD%d" % i] = wr
    tri = A["tri%d" % i]; E, f1, f2 = adjacency(tri); L0 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); n0 = normals(P, tri)
    a0 = np.degrees(np.arccos(np.clip((n0[f1] * n0[f2]).sum(1), -1, 1))); boxE = box[E[:, 0]] & box[E[:, 1]]; chE = ch[tri[f1]].any(1) | ch[tri[f2]].any(1)
    boots = {s: np.where((sh == SHELLS.index("boot_" + s)))[0] for s in "lr"}
    for c in CLIPS:
        Pose = A[c + "_pose"]; res = {}; per = {}
        for tag, W in (("r2", W2), ("r3", W3)):
            smax = np.zeros(len(E)); smin = np.full(len(E), 9.0); fmax = np.zeros(len(E)); probe = []; rad = []; X0 = []; lows = []; bmin = np.full(3, 1e9); bmax = np.full(3, -1e9); byp = {}; far = (0, 0, "", None)
            for f in range(len(Pose)):
                Mi = np.einsum("bij,bjk->bik", Pose[f], Ri); X = skin(Pb, W, Mi) * UEC
                L = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) / L0; n1 = normals(X, tri); a1 = np.degrees(np.arccos(np.clip((n1[f1] * n1[f2]).sum(1), -1, 1))) - a0
                smax = np.maximum(smax, L); smin = np.minimum(smin, L); fmax = np.maximum(fmax, a1); probe.append(float(np.linalg.norm(X[PROBE[i][0]] - X[PROBE[i][1]])))
                r = np.hypot(X[:, 0], X[:, 1]); rad.append(float(r.max())); bmin = np.minimum(bmin, X.min(0)); bmax = np.maximum(bmax, X.max(0)); lows.append(float(X[:, 2].min()))
                if r.max() > far[0]: far = (float(r.max()), f, SHELLS[sh[int(r.argmax())]], X[int(r.argmax())].round(2).tolist())
                for si, sn in enumerate(SHELLS):
                    m = sh == si
                    if m.any(): byp[sn] = max(byp.get(sn, 0.0), float(r[m].max()))
                if i == 0: X0.append(X)
            res[tag] = {"probeEdgeCm": {"bind": round(float(np.linalg.norm(P[PROBE[i][0]] - P[PROBE[i][1]])), 4), "max": round(max(probe), 4), "min": round(min(probe), 4),
                                         "frame27": round(probe[27], 4) if c == "engineer_idle" else None},
                        "backRegionEdges": {"stretchMin": round(float(smin[boxE].min()), 4), "stretchMax": round(float(smax[boxE].max()), 4), "foldIncreaseMaxDeg": round(float(fmax[boxE].max()), 2)},
                        "changedAreaEdges": {"edges": int(chE.sum()), "stretchMin": round(float(smin[chE].min()), 4), "stretchMax": round(float(smax[chE].max()), 4), "foldIncreaseMaxDeg": round(float(fmax[chE].max()), 2),
                                             "foldIncreaseP99Deg": round(float(np.percentile(fmax[chE], 99)), 2), "edgesFoldOver30Deg": int((fmax[chE] > 30).sum())},
                        "wholeMesh": {"stretchMin": round(float(smin.min()), 4), "stretchMax": round(float(smax.max()), 4), "foldIncreaseMaxDeg": round(float(fmax.max()), 2)}}
            per[tag] = {"fold": fmax, "rad": rad, "bmin": bmin, "bmax": bmax, "lows": lows, "byp": byp, "far": far, "X0": X0}
        d = per["r3"]["fold"] - per["r2"]["fold"]; top = np.argsort(-d)[:5]
        res["foldChangeR2toR3"] = {"edgesGrewOver10Deg": int((d > 10).sum()), "edgesShrankOver10Deg": int((d < -10).sum()),
                                   "largestGrowth": [{"edgeMidCm": ((P[E[e, 0]] + P[E[e, 1]]) / 2).round(1).tolist(), "r2Deg": round(float(per["r2"]["fold"][e]), 1), "r3Deg": round(float(per["r3"]["fold"][e]), 1)} for e in top]}
        if i == 0:
            boot_same = max(boot_same, max(float(np.abs(a[np.r_[boots["l"], boots["r"]]] - b[np.r_[boots["l"], boots["r"]]]).max()) for a, b in zip(per["r2"]["X0"], per["r3"]["X0"])))
            vel = 0.0
            if c == "engineer_walk":
                low = P[boots["l"]]; low = low[low[:, 2] < low[:, 2].min() + 0.3]; heel_x = low[:, 0].min(); WP = AN["walkParams"]
                vel = (WP["xHeelStrike"] + (H["ball_l"][0] - heel_x) - WP["xBallToeOff"]) / (WP["duty"] * WP["T"])
            fs = {}
            for tag in ("r2", "r3"):
                X0 = per[tag]["X0"]; N = len(X0) - 1; sl = {"l": [], "r": []}
                for f in range(1, len(X0)):
                    for s in "lr":
                        a, b = X0[f - 1][boots[s]], X0[f][boots[s]]; pl = (a[:, 2] < 0.2) & (b[:, 2] < 0.2)
                        if pl.any():
                            dx = (b[pl, 0] - a[pl, 0]) + vel / FPS; dy = b[pl, 1] - a[pl, 1]; sl[s].append((f, float(np.sqrt(dx * dx + dy * dy).max()), float(np.abs(b[pl, 2] - a[pl, 2]).max())))
                fs[tag] = {s: {"plantedFramePairs": len(sl[s]), "maxDriftCm": round(max([x[1] for x in sl[s]], default=0.0), 4), "maxDzCm": round(max([x[2] for x in sl[s]], default=0.0), 4)} for s in "lr"}
                if vel:
                    for s, o in (("l", 0.0), ("r", 0.5)):
                        fl = [x[1] for x in sl[s] if all(WP["heelRocker"] <= ((ff / N - o) % 1.0) <= WP["flatEnd"] for ff in (x[0] - 1, x[0]))]
                        fs[tag][s].update({"flatPhasePairs": len(fl), "flatPhaseMaxDriftCm": round(max(fl, default=0.0), 4)})
            fs["walkSpeedCmPerS"] = round(vel, 4) if vel else 0.0; fs["r2Report"] = AN["clips"][c]["footSlide"]; OUT["footSlide"][c] = fs
        for tag in ("r2", "r3"):
            q = per[tag]; e_ = env[c].setdefault(tag, {"maxRadialCmPerLOD": [], "boundsMinCmPerLOD": [], "boundsMaxCmPerLOD": [], "radialPerFrameCmPerLOD": []})
            e_["maxRadialCmPerLOD"].append(round(max(q["rad"]), 4)); e_["boundsMinCmPerLOD"].append(q["bmin"].round(4).tolist()); e_["boundsMaxCmPerLOD"].append(q["bmax"].round(4).tolist())
            e_["radialPerFrameCmPerLOD"].append([round(x, 3) for x in q["rad"]])
            if i == 0: e_.update({"lowestPointCmLOD0": round(min(q["lows"]), 4), "maxRadialCmByPartLOD0": {k: round(v, 4) for k, v in q["byp"].items()},
                                  "farthestVertexLOD0": {"radialCm": round(q["far"][0], 4), "frame": q["far"][1], "part": q["far"][2], "posCm": q["far"][3]}})
        OUT["deformation"].setdefault("LOD%d" % i, {})[c] = res
        print("G006_R3CHECK LOD%d %s probe %s->%s | changed edges fold %s->%s | whole fold %s->%s" % (i, c, res["r2"]["probeEdgeCm"]["max"], res["r3"]["probeEdgeCm"]["max"], res["r2"]["changedAreaEdges"]["foldIncreaseMaxDeg"],
              res["r3"]["changedAreaEdges"]["foldIncreaseMaxDeg"], res["r2"]["wholeMesh"]["foldIncreaseMaxDeg"], res["r3"]["wholeMesh"]["foldIncreaseMaxDeg"]), flush=True)
OUT["footSlideBootVerticesMaxDiffR2R3Cm"] = boot_same
VE = CT["visualEnvelope"]
for c in CLIPS:
    for tag in ("r2", "r3"):
        e_ = env[c][tag]; e_["depthCmPerLOD"] = [round(mx_[0] - mn[0], 4) for mn, mx_ in zip(e_["boundsMinCmPerLOD"], e_["boundsMaxCmPerLOD"])]
        e_["widthCmPerLOD"] = [round(mx_[1] - mn[1], 4) for mn, mx_ in zip(e_["boundsMinCmPerLOD"], e_["boundsMaxCmPerLOD"])]
    env[c]["r2Report"] = {k: AN["clips"][c][k] for k in ("maxRadialCmPerLOD", "boundsMinCm", "boundsMaxCm", "lowestPointCm")}
OUT["envelope"] = env
# ---------------------------------------------------------------- criteria
L = lambda i: OUT["deformation"]["LOD%d" % i]
crit = {"geometryUvSkeletonAnimationUnchanged": OUT["identity"]["allEqual"],
        "numpySkinningMatchesBlender": max(OUT["lbsCheck"]["r2"] + OUT["lbsCheck"]["r3"]) < 1e-3,
        "changesOnlyOnBodyShell": all(OUT["weights"]["LOD%d" % i]["changedOutsideBodyShell"] == 0 for i in range(3)),
        "atMost4InfluencesNormalised": all(OUT["weights"]["LOD%d" % i]["maxInfluencesR3"] <= 4 and OUT["weights"]["LOD%d" % i]["weightSumAbsErrMaxR3"] < 1e-5 for i in range(3)),
        "backRegionLimbWeight<=1e-4": all(OUT["weights"]["LOD%d" % i]["backRegion"]["limbWeightSumMaxR3"] <= 1e-4 for i in range(3)),
        "probeIdle27<=1.5xBind": all(L(i)["engineer_idle"]["r3"]["probeEdgeCm"]["frame27"] <= 1.5 * L(i)["engineer_idle"]["r3"]["probeEdgeCm"]["bind"] for i in range(3)),
        "probeAllFrames<=1.5xBind": all(L(i)[c]["r3"]["probeEdgeCm"]["max"] <= 1.5 * L(i)[c]["r3"]["probeEdgeCm"]["bind"] for i in range(3) for c in CLIPS),
        "backRegionStretchWithin0.8..1.25": all(0.8 <= L(i)[c]["r3"]["backRegionEdges"]["stretchMin"] and L(i)[c]["r3"]["backRegionEdges"]["stretchMax"] <= 1.25 for i in range(3) for c in CLIPS),
        "wholeMeshFoldNotAboveR2": all(L(i)[c]["r3"]["wholeMesh"]["foldIncreaseMaxDeg"] <= L(i)[c]["r2"]["wholeMesh"]["foldIncreaseMaxDeg"] + 0.05 for i in range(3) for c in CLIPS),
        "changedAreaFoldBelowR2": all(L(i)[c]["r3"]["changedAreaEdges"]["foldIncreaseMaxDeg"] < L(i)[c]["r2"]["changedAreaEdges"]["foldIncreaseMaxDeg"] for i in range(3) for c in CLIPS),
        "radial<=30AllClipsAllLODs": all(max(env[c]["r3"]["maxRadialCmPerLOD"]) <= VE["idleWalkRadialExtentMaxCm"] for c in CLIPS),
        "radialNotEnlarged": all(env[c]["r3"]["maxRadialCmPerLOD"][i] <= env[c]["r2"]["maxRadialCmPerLOD"][i] + 1e-3 for c in CLIPS for i in range(3)),
        "standingDepth<=42": all(max(env[c]["r3"]["depthCmPerLOD"]) <= VE["standingBodyDepthMaxCm"] for c in ("engineer_idle", "engineer_wait")),
        "boundsNotEnlarged": all(all(env[c]["r3"]["boundsMinCmPerLOD"][i][k] >= env[c]["r2"]["boundsMinCmPerLOD"][i][k] - 1e-3 and env[c]["r3"]["boundsMaxCmPerLOD"][i][k] <= env[c]["r2"]["boundsMaxCmPerLOD"][i][k] + 1e-3
                                     for k in range(3)) for c in CLIPS for i in range(3)),
        "footSlideUnchanged": boot_same == 0.0}
OUT["criteria"] = crit; OUT["pass"] = all(crit.values())
json.dump(OUT, open(OUTP, "w", encoding="utf-8"), indent=1); print("G006_R3CHECK", "PASS" if OUT["pass"] else "FAIL", {k: v for k, v in crit.items() if not v}, flush=True)

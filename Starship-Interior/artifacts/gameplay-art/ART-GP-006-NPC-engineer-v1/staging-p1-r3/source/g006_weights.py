# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): torso weight correction for the body shell of the three LODs (pure numpy,
# imported by g006_model.py for rebuilds and by g006_r3.py for the r2 -> r3 repair).
# Cause: the body cage is a coarse box; the nearest-bone-segment rule gave its two back-side corners (-14.3, +-17.4, 117.7) 100% upperarm and
# the four waist corners (z ~ 103) 50% thigh, and subdivision spread these weights over the whole back (back centre 57% upperarm + 14% thigh).
# With the arms lowered 37-51 deg from the A pose, the back centre followed the arms: long fold, high-vis band pulled into an arch.
# Fix (weights only - positions, topology, UVs untouched): on the trunk (body shell from under the belt to under the collar) the weights become
#   W = m_l * A_l + m_r * A_r + (1 - m_l - m_r) * T
#   T   : spine-chain profile by height (pelvis / spine_01 / spine_02 with the generator's joint blends) plus a clavicle share on the upper sides;
#   m_s : geometric arm membership around the shoulder joint (distance t along the upper-arm axis, distance r from it), 0 on the torso wall,
#         1 on the arm tube, a smooth band at the armhole;
#   A_s : the vertex's own weights restricted to that arm chain + spine_02 (unchanged on the arm itself).
# Blended in with a height mask C (0 under the belt / collar shells, 1 on the visible trunk), so arms, legs, shoulders, hips and every other
# shell keep their r2 weights bit for bit. Then top-4 limit and normalisation on the changed vertices only.
import numpy as np
P_DEF = {"beltLow": 99.0, "beltHigh": 104.0, "collarLow": 143.0, "collarHigh": 146.5, "armT0": -6.0, "armT1": 12.0, "armT1Top": 4.0, "armR0": 8.0, "armR1": 20.0, "midY": 12.5,
         "iters": 6000, "clavY0": 4.0, "clavY1": 13.0, "clavZ0": 130.0, "clavZ1": 143.0, "minWeight": 1e-4}
def ramp(x, a, b): u = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0); return u * u * (3 - 2 * u)
def harmonic(P, E, body, one, zero, iters):
    """Membership 1 on `one`, 0 on `zero`, harmonic (inverse-edge-length weighted mean of the neighbours) on the remaining body vertices, so the
    armhole blend spreads over the whole free band instead of one edge. Jacobi iterations; returns the field and the last max update."""
    n = len(P); m = np.where(one, 1.0, 0.0); free = body & ~one & ~zero
    sel = body[E[:, 0]] & body[E[:, 1]]; a, b = E[sel, 0], E[sel, 1]; w = 1.0 / np.maximum(np.linalg.norm(P[a] - P[b], axis=1), 1e-6)
    den = np.bincount(a, w, n) + np.bincount(b, w, n); den[den == 0] = 1.0; step = 0.0
    for _ in range(iters):
        new = (np.bincount(a, w * m[b], n) + np.bincount(b, w * m[a], n)) / den; step = float(np.abs(new[free] - m[free]).max()) if free.any() else 0.0; m[free] = new[free]
    return m, step
def spine_profile(z, H, T):
    """Generator rule on the spine chain only: 0.5 shares at the joints, linear blends over 22% of each segment, no thigh / arm candidates."""
    chain = ["pelvis", "spine_01", "spine_02"]; out = np.zeros((len(z), 3))
    lo = [H[n][2] for n in chain]; hi = [T[n][2] for n in chain]
    for k, n in enumerate(chain):
        t = np.clip((z - lo[k]) / (hi[k] - lo[k]), 0, 1); m = (z >= lo[k] if k else np.ones(len(z), bool)) & (z < hi[k] if k < 2 else np.ones(len(z), bool))
        w = np.ones(len(z)); a_par = np.where(t < 0.22, 0.5 * (1 - t / 0.22), 0.0) if k else np.zeros(len(z)); a_kid = np.where(t > 0.78, 0.5 * (t - 0.78) / 0.22, 0.0) if k < 2 else np.zeros(len(z))
        out[m, k] += (w - a_par - a_kid)[m]
        if k: out[m, k - 1] += a_par[m]
        if k < 2: out[m, k + 1] += a_kid[m]
    return chain, out
def torso_fix(P, W, body, E, names, H, T, prm=None):
    """P (n,3) rest positions in UE cm (x forward, y right, z up); W (n,nb) weights in `names` order; body: body-shell mask; E (m,2) mesh edges;
    H / T: bone heads / tails (UE cm).
    Returns (new weights, per-vertex mask C, report dict, arm membership). Vertices with C == 0 are returned bit-identical."""
    p = dict(P_DEF, **(prm or {})); bi = {n: i for i, n in enumerate(names)}; n = len(P); W = np.asarray(W, float); Wn = W.copy()
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    C = body * ramp(z, p["beltLow"], p["beltHigh"]) * (1 - ramp(z, p["collarLow"], p["collarHigh"]))
    chain, S = spine_profile(z, H, T); Tw = np.zeros_like(W)
    cl = {s: ramp((-1 if s == "l" else 1) * y, p["clavY0"], p["clavY1"]) * ramp(z, p["clavZ0"], p["clavZ1"]) for s in "lr"}
    for k, c in enumerate(chain): Tw[:, bi[c]] = (1 - cl["l"] - cl["r"]) * S[:, k]
    for s in "lr": Tw[:, bi["clavicle_" + s]] += cl[s]
    M = {}; A = {}; steps = {}
    for s in "lr":
        sh = H["upperarm_" + s]; d = T["upperarm_" + s] - sh; d = d / np.linalg.norm(d); rel = P - sh; t = rel @ d; r = np.linalg.norm(rel - t[:, None] * d, axis=1)
        inner = np.array([0.0, 0.0, -1.0]) + d * d[2]; inner /= np.linalg.norm(inner)   # "down" orthogonal to the arm axis: points into the armpit
        q = rel - t[:, None] * d; c = (q @ inner) / np.maximum(np.linalg.norm(q, axis=1), 1e-9)   # +1 under the arm (towards the armpit), -1 on top of the shoulder
        t1 = p["armT1Top"] + (p["armT1"] - p["armT1Top"]) * ramp(c, -0.2, 0.8)
        one = body & (t >= t1) & (r <= p["armR0"])                                  # the arm tube past the armhole (the band reaches further only under the arm)
        zero = body & ((r >= p["armR1"]) | (np.abs(y) <= p["midY"]) | ((-1 if s == "l" else 1) * y <= 0) | (t <= p["armT0"]))   # torso wall, centre strip, other side, neck side
        M[s], steps[s] = harmonic(P, E, body, one, zero & ~one, p["iters"])
        keep = [bi[b] for b in ("clavicle_" + s, "upperarm_" + s, "lowerarm_" + s, "hand_" + s, "spine_02")]
        As = np.zeros_like(W); As[:, keep] = W[:, keep]; sm = As.sum(1); empty = sm < 1e-6
        As[~empty] /= sm[~empty, None]; As[empty, bi["upperarm_" + s]] = 1.0; A[s] = As
    ms = M["l"] + M["r"]; over = ms > 1; M["l"][over] /= ms[over]; M["r"][over] /= ms[over]; ms = M["l"] + M["r"]
    Wfix = M["l"][:, None] * A["l"] + M["r"][:, None] * A["r"] + (1 - ms)[:, None] * Tw
    ch = np.where(C > 0)[0]
    Wc = (1 - C[ch, None]) * W[ch] + C[ch, None] * Wfix[ch]
    Wc[Wc < p["minWeight"]] = 0.0
    order = np.argsort(-Wc, axis=1)
    for j in range(4, Wc.shape[1]): Wc[np.arange(len(ch)), order[:, j]] = 0.0
    Wc /= Wc.sum(1, keepdims=True)
    real = np.abs(Wc - W[ch]).max(1) > 1e-6                   # vertices whose weights did not really move keep their stored values bit for bit
    Wn[ch[real]] = Wc[real]; C = np.where(np.isin(np.arange(n), ch[real]), C, 0.0)
    rep = {"params": p, "changedVertices": int(real.sum()), "fullyCorrected": int(((C >= 1 - 1e-12)).sum()), "armMembershipMax": float(ms[ch].max()) if len(ch) else 0.0,
           "harmonicLastStep": steps}
    return Wn, C, rep, ms
def apply_blender(o, names, H, T, ue_scale, prm=None):
    """Read one Blender LOD (vertex positions, edges, face 'shell' attribute, vertex groups), run torso_fix and write the changed vertices back
    into the vertex groups (weight 0 removes the vertex from the group). ue_scale: per-axis factor from mesh units to UE cm, e.g. (1, -1, 1) for
    the native-cm source or (100, -100, 100) inside g006_model.py. Positions, topology, UVs and attributes are never touched."""
    me = o.data; n = len(me.vertices); bi = {b: i for i, b in enumerate(names)}
    co = np.zeros(n * 3); me.vertices.foreach_get("co", co); P = co.reshape(-1, 3) * np.asarray(ue_scale, float)
    e = np.zeros(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", e); E = e.reshape(-1, 2)
    sh = np.zeros(len(me.polygons), np.int64); me.attributes["shell"].data.foreach_get("value", sh)
    ls = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get("loop_start", ls); lt = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get("loop_total", lt)
    assert (ls == np.r_[0, np.cumsum(lt)[:-1]]).all(), "polygon loops are not contiguous"
    lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", lv); body = np.zeros(n, bool); body[lv[np.repeat(sh == 0, lt)]] = True
    grp = {g.index: bi[g.name] for g in o.vertex_groups}; W = np.zeros((n, len(names))); present = np.zeros((n, len(names)), bool)
    for v in me.vertices:
        for g in v.groups: W[v.index, grp[g.group]] = g.weight; present[v.index, grp[g.group]] = True
    Wn, C, rep, ms = torso_fix(P, W, body, E, names, H, T, prm)
    VG = {g.name: g for g in o.vertex_groups}
    for v in np.where(C > 0)[0]:
        for b in range(len(names)):
            w = float(Wn[v, b])
            if w > 0:
                if names[b] not in VG: VG[names[b]] = o.vertex_groups.new(name=names[b])
                VG[names[b]].add([int(v)], w, 'REPLACE')
            elif present[v, b]: VG[names[b]].remove([int(v)])
    rep["bodyVertices"] = int(body.sum()); rep["changedIndices"] = [int(v) for v in np.where(C > 0)[0]]
    return rep, W, Wn, P, body

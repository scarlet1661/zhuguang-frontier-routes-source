# ART-GP-006-NPC engineer v1 (Claude): the three first-delivery clips on the shared skeleton - engineer_idle, engineer_walk (in place),
# engineer_wait - keyed on every frame (30 fps, linear), root never keyed away from rest (no root motion), plus per-frame measurement.
# Pose model: every bone gets a world-space delta rotation D about its own head, expressed in its parent's transported frame
# (Blender basis = Rot_rest^T . D . Rot_rest, pelvis location = Rot_rest^T . offset); legs (and the waiting arms) are solved with an analytic
# two-bone IK against explicit foot / hand targets, so planted soles move exactly with the ground (-v for the walk, 0 for idle / wait).
# Measured per frame on every LOD: horizontal radial extent from the vertical axis through the origin, bounds, lowest point, and the
# drift of the planted boot-sole vertices against the ground (foot sliding); the numpy FK is checked against Blender's own pose.
# Usage: blender -b Engineer_model.blend --python g006_anim.py -- <out dir> [walk params json]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]
WP = {"T": 1.0, "duty": 0.62, "xHeelStrike": -1.0, "xBallToeOff": -12.1, "pitchHeelStrike": 10.0, "pitchToeOff": 46.0, "heelRocker": 0.10, "flatEnd": 0.36,
      "footY": 8.5, "pelvisZ": -1.15, "bob": 0.6, "sway": 1.0, "yaw": 3.0, "roll": 1.5, "lift": 3.0, "armHang": 8.0, "armSwing": 5.5, "elbow": 9.0, "elbowFwd": 3.0, "foreIn": 11.0, "lean": 2.0}
if len(argv) > 1 and argv[1]: WP.update(json.load(open(argv[1], encoding="utf-8")))
for d in ("blend", "data"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SC = bpy.context.scene; FPS = 30; SC.render.fps = FPS; SC.render.fps_base = 1.0
ARM = bpy.data.objects["SK_Engineer"]; AD = ARM.data
NAMES = [b.name for b in AD.bones]; PAR = {b.name: (b.parent.name if b.parent else None) for b in AD.bones}
REST = {b.name: np.array(b.matrix_local, float) for b in AD.bones}; ROT = {n: REST[n][:3, :3] for n in NAMES}; HEAD = {n: REST[n][:3, 3] for n in NAMES}
TAIL = {b.name: np.array(b.tail_local, float) for b in AD.bones}
I3 = np.eye(3); X, Y, Z = np.eye(3)
def ue(x, y, z): return np.array([x / 100.0, -y / 100.0, z / 100.0])
def rot(axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return I3 + math.sin(t) * K + (1 - math.cos(t)) * (K @ K)
def aim(a, b):                                               # minimal rotation taking direction a to direction b
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); c = np.cross(a, b); s = np.linalg.norm(c); d = float(a @ b)
    if s < 1e-12: return I3.copy()
    return rot(c, math.degrees(math.atan2(s, d)))
def frame(d, ref): d = d / np.linalg.norm(d); w = ref - (ref @ d) * d; w /= np.linalg.norm(w); return np.stack([d, w, np.cross(d, w)], 1)
def fk(D, off):
    W = {}
    for n in NAMES:
        A = np.eye(4); Dm = D.get(n, I3); A[:3, :3] = Dm; A[:3, 3] = HEAD[n] - Dm @ HEAD[n]
        if n == "pelvis": A[:3, 3] += off
        p = PAR[n]; Pp = W[p] @ np.linalg.inv(REST[p]) if p else np.eye(4); W[n] = Pp @ A @ REST[n]
    return W
def wdelta(W, n): return W[n][:3, :3] @ ROT[n].T
def smooth(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def herm(p0, v0, p1, v1, u, T):
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * p0 + h10 * T * v0 + h01 * p1 + h11 * T * v1
# ---------------------------------------------------------------- rest landmarks
L1 = {s: np.linalg.norm(HEAD["calf_" + s] - HEAD["thigh_" + s]) for s in "lr"}; L2 = {s: np.linalg.norm(HEAD["foot_" + s] - HEAD["calf_" + s]) for s in "lr"}
A1 = {s: np.linalg.norm(HEAD["lowerarm_" + s] - HEAD["upperarm_" + s]) for s in "lr"}; A2 = {s: np.linalg.norm(HEAD["hand_" + s] - HEAD["lowerarm_" + s]) for s in "lr"}
LOD = [bpy.data.objects["SK_Engineer_LOD%d" % i] for i in range(3)]
def shell_verts(ob, shells):
    me = ob.data; sh = np.zeros(len(me.polygons), int); me.attributes["shell"].data.foreach_get("value", sh); out = set()
    for p in me.polygons:
        if sh[p.index] in shells: out.update(p.vertices)
    return np.array(sorted(out))
RCO = np.zeros(len(LOD[0].data.vertices) * 3); LOD[0].data.vertices.foreach_get("co", RCO); RCO = RCO.reshape(-1, 3)
BOOT = {"l": shell_verts(LOD[0], {2}), "r": shell_verts(LOD[0], {3})}   # SHELLS order of g006_model.py: boot_l = 2, boot_r = 3
SHELLS = ["body", "head", "boot_l", "boot_r", "glove_l", "glove_r", "belt", "collar", "pad_l", "pad_r"]; VSHELL = [""] * len(RCO)
SIDX = [shell_verts(LOD[0], {si}) for si in range(len(SHELLS))]
for si in range(len(SHELLS)):
    for i in SIDX[si]: VSHELL[i] = SHELLS[si]
HEEL = {}
for s in "lr":
    P = RCO[BOOT[s]]; low = P[P[:, 2] < P[:, 2].min() + 0.003]; HEEL[s] = np.array([low[:, 0].min(), np.mean(low[:, 1]), P[:, 2].min()])   # heel contact (back of the flat sole)
# ---------------------------------------------------------------- leg / arm IK
def leg_ik(s, W_p, Qp, ankle, pole):
    H = (W_p @ np.linalg.inv(REST["pelvis"]) @ np.append(HEAD["thigh_" + s], 1))[:3]; d = ankle - H; dl = np.linalg.norm(d); reach = L1[s] + L2[s]
    stretch = max(0.0, dl - reach * 0.9999); dl_ = min(dl, reach * 0.9999); u = d / dl
    w = pole - (pole @ u) * u; w /= np.linalg.norm(w); ca = (L1[s] ** 2 + dl_ ** 2 - L2[s] ** 2) / (2 * L1[s] * dl_); sa = math.sqrt(max(0.0, 1 - ca * ca))
    K = H + L1[s] * (ca * u + sa * w); A_ = H + dl_ * u
    t0, c0 = HEAD["calf_" + s] - HEAD["thigh_" + s], HEAD["foot_" + s] - HEAD["calf_" + s]
    Qt = frame(K - H, w) @ frame(t0, X).T; Qc = frame(A_ - K, w) @ frame(c0, X).T
    return Qt, Qc, stretch
def arm_ik(s, W, wrist, pole, hand_dir, hand_w, twist_share=0.5):
    Pc = W["clavicle_" + s] @ np.linalg.inv(REST["clavicle_" + s]); Qcl = Pc[:3, :3]
    S = (Pc @ np.append(HEAD["upperarm_" + s], 1))[:3]; d = wrist - S; dl = min(np.linalg.norm(d), (A1[s] + A2[s]) * 0.9999); u = d / np.linalg.norm(d)
    w = pole - (pole @ u) * u; w /= np.linalg.norm(w); ca = (A1[s] ** 2 + dl ** 2 - A2[s] ** 2) / (2 * A1[s] * dl); sa = math.sqrt(max(0.0, 1 - ca * ca))
    E = S + A1[s] * (ca * u + sa * w); Wr = S + dl * u
    u0, f0, h0 = HEAD["lowerarm_" + s] - HEAD["upperarm_" + s], HEAD["hand_" + s] - HEAD["lowerarm_" + s], TAIL["hand_" + s] - HEAD["hand_" + s]
    Qua = frame(E - S, w) @ frame(u0, -X).T                  # rest elbow points backwards (-X)
    Qh = frame(hand_dir, hand_w) @ frame(h0, X).T            # rest mitten width axis = forward (thumb side)
    Qf_follow = frame(Wr - E, Qua @ (-X)) @ frame(f0, -X).T  # forearm with no extra twist vs the upper arm
    Qf_hand = aim(Qh @ (f0 / np.linalg.norm(f0)), Wr - E) @ Qh   # forearm twisted fully like the hand
    qa, qb = Matrix(Qf_follow.tolist()).to_quaternion(), Matrix(Qf_hand.tolist()).to_quaternion()
    Qla = np.array(qa.slerp(qb, twist_share).to_matrix()); Qla = aim(Qla @ (f0 / np.linalg.norm(f0)), Wr - E) @ Qla
    return {"upperarm_" + s: Qcl.T @ Qua, "lowerarm_" + s: Qua.T @ Qla, "hand_" + s: Qla.T @ Qh}
def arm_hang(s, Qparent, hang, swing, elbow, wrist=4.0, fwd=0.0, fore_in=9.0):
    sg = 1 if s == "l" else -1                               # Blender +Y = character left
    u0 = HEAD["lowerarm_" + s] - HEAD["upperarm_" + s]; tgt = np.array([math.sin(math.radians(fwd)), sg * math.sin(math.radians(hang)), -math.cos(math.radians(hang))])
    Dua = rot(Y, swing) @ aim(u0, tgt)
    hinge = np.cross(u0 / np.linalg.norm(u0), X)             # elbow flexion axis: positive angles swing the forearm forward on both sides
    return {"upperarm_" + s: Dua, "lowerarm_" + s: rot(X, -fore_in * sg) @ rot(hinge, elbow), "hand_" + s: rot(hinge, wrist)}   # forearm drawn back in past the hips
# ---------------------------------------------------------------- foot placement
def foot_pose(s, pivot_rest, pivot_world, pitch, yaw=0.0, toe_rel=0.0):
    """Foot rotated by pitch (deg, + = toe up) about the lateral axis and yaw about Z, so that pivot_rest lands on pivot_world."""
    Qf = rot(Z, yaw) @ rot(Y, -pitch); ankle = pivot_world + Qf @ (HEAD["foot_" + s] - pivot_rest)
    return Qf, ankle, rot(Z, yaw) @ rot(Y, -(pitch + toe_rel))
def assemble(Qp, off, spine, legs, arms_fn, head_fix=True, look=0.0, nod=0.0):
    D = {"pelvis": Qp}; D.update(spine)
    W = fk(D, off); St = {}
    for s, (Qf, ankle, Qb, pole) in legs.items():
        Qt, Qc, st = leg_ik(s, W["pelvis"], Qp, ankle, pole); St[s] = st
        D["thigh_" + s] = Qp.T @ Qt; D["calf_" + s] = Qt.T @ Qc; D["foot_" + s] = Qc.T @ Qf; D["ball_" + s] = Qf.T @ Qb
    W = fk(D, off); D.update(arms_fn(W)); W = fk(D, off)
    if head_fix: D["head"] = wdelta(W, "neck_01").T @ rot(Z, look) @ rot(Y, nod)   # head held level in the world: heading = look, nod + = chin down
    return D, off, St
# ---------------------------------------------------------------- clips
def pose_idle(t):
    T = 4.0; ph = 2 * math.pi * t / T; br = math.sin(ph)                                  # one slow breath and one sway per loop
    off = ue(0.0, 0.45 * math.sin(ph + 0.6), -0.8 + 0.12 * br); Qp = rot(Z, 0.8 * math.sin(ph + 0.6)) @ rot(X, 0.5 * math.sin(ph + 0.6))
    spine = {"spine_01": rot(Y, 0.5 + 0.35 * br), "spine_02": rot(Y, -0.6 * br) @ rot(Z, -0.6 * math.sin(ph + 0.6)), "neck_01": rot(Y, 1.0),
             "clavicle_l": rot(X, -0.6 * br), "clavicle_r": rot(X, 0.6 * br)}
    legs = {}
    for s, sg in (("l", 1), ("r", -1)):
        piv = HEAD["foot_" + s]; Qf, ankle, Qb = foot_pose(s, piv, piv, 0.0, 5.0 * sg); legs[s] = (Qf, ankle, Qb, rot(Z, 5.0 * sg) @ X)
    arms = lambda W: {**arm_hang("l", None, 8.0, 2.0 + 0.8 * br, 11.0, 5.0, 2.0), **arm_hang("r", None, 8.0, 2.0 - 0.8 * br, 11.0, 5.0, 2.0)}
    return assemble(Qp, off, spine, legs, arms, look=1.2 * math.sin(ph), nod=1.0 + 0.6 * br)
def walk_foot(s, phase):
    """Foot pivot / pitch for one foot; phase 0 = this foot's heel strike. Returns (Qf, ankle, Qb, stance flag)."""
    T, d = WP["T"], WP["duty"]; v = VW / 100.0; ph = phase % 1.0; y = WP["footY"] * (1 if s == "l" else -1)
    heel_r, ball_r = HEEL[s], HEAD["ball_" + s]; dhb = ball_r[0] - heel_r[0]; dy = y / 100.0 - HEAD["foot_" + s][1]   # whole foot shifted sideways by dy
    def stance(p):
        gx = WP["xHeelStrike"] / 100.0 - v * p * T
        if p <= WP["heelRocker"]:
            pit = WP["pitchHeelStrike"] * (1 - smooth(p / WP["heelRocker"])); return foot_pose(s, heel_r, np.array([gx, heel_r[1] + dy, heel_r[2]]), pit)
        if p <= WP["flatEnd"]: return foot_pose(s, heel_r, np.array([gx, heel_r[1] + dy, heel_r[2]]), 0.0)
        k = (p - WP["flatEnd"]) / (d - WP["flatEnd"]); pit = -WP["pitchToeOff"] * (k ** 1.6)
        Qf, ankle, Qb = foot_pose(s, ball_r, np.array([gx + dhb, ball_r[1] + dy, ball_r[2]]), pit); return Qf, ankle, I3.copy()
    if ph < d:
        Qf, ankle, Qb = stance(ph); return Qf, ankle, Qb, True
    u = (ph - d) / (1 - d); Tsw = (1 - d) * T; e = 1e-4
    a0 = stance(d)[1]; v0 = (stance(d)[1] - stance(d - e)[1]) / (e * T); a1 = stance(0.0)[1]; v1 = (stance(e)[1] - stance(0.0)[1]) / (e * T)
    ankle = herm(a0, v0, a1, v1, u, Tsw) + np.array([0, 0, WP["lift"] / 100.0 * math.sin(math.pi * u) ** 1.2])
    if u < 0.5: pit = -WP["pitchToeOff"] + (WP["pitchToeOff"] + 3.0) * smooth(u / 0.5)
    else: pit = 3.0 + (WP["pitchHeelStrike"] - 3.0) * smooth((u - 0.5) / 0.5)
    Qf = rot(Y, -pit); toe = WP["pitchToeOff"] * (1 - smooth(u / 0.35))
    return Qf, ankle, rot(Y, -(pit + toe)), False
def pose_walk(t):
    T = WP["T"]; ph = (t / T) % 1.0; c2 = math.cos(2 * math.pi * ph); s2 = math.sin(2 * math.pi * ph)
    off = np.array([0.0, WP["sway"] * s2, WP["pelvisZ"] - WP["bob"] * math.cos(4 * math.pi * ph)]) / 100.0   # Blender axes: +Y = left, sway over the stance foot
    yaw = -WP["yaw"] * c2; Qp = rot(Z, yaw) @ rot(X, WP["roll"] * s2) @ rot(Y, WP["lean"] * 0.5)
    spine = {"spine_01": rot(Y, WP["lean"] * 0.5) @ rot(Z, -0.5 * yaw), "spine_02": rot(Z, -0.7 * yaw), "neck_01": rot(Y, 1.5)}
    legs = {}
    for s, o in (("l", 0.0), ("r", 0.5)):
        Qf, ankle, Qb, st = walk_foot(s, ph - o); legs[s] = (Qf, ankle, Qb, X)
    sw = WP["armSwing"]
    arms = lambda W: {**arm_hang("l", None, WP["armHang"], sw * c2, WP["elbow"] + WP["elbowFwd"] * max(0.0, -c2), 4.0, 0.0, WP["foreIn"]),
                      **arm_hang("r", None, WP["armHang"], -sw * c2, WP["elbow"] + WP["elbowFwd"] * max(0.0, c2), 4.0, 0.0, WP["foreIn"])}
    return assemble(Qp, off, spine, legs, arms, look=0.0, nod=2.0)
def pose_wait(t):
    T = 6.0; ph = 2 * math.pi * t / T; sh = -math.cos(ph)                                 # weight right -> left -> right, once per loop (Blender +Y = left)
    off = np.array([0.0, 2.0 * sh, -1.0 - 0.4 * abs(math.sin(ph))]) / 100.0; Qp = rot(X, 1.8 * sh) @ rot(Z, -2.0 * sh)   # unloaded hip drops
    br = math.sin(2 * ph)
    spine = {"spine_01": rot(Y, 2.0 + 0.3 * br) @ rot(X, -1.0 * sh), "spine_02": rot(Y, -0.4 * br) @ rot(Z, 1.5 * sh), "neck_01": rot(Y, 2.5)}
    look = 18.0 * smooth((t - 0.8) / 1.2) * (1 - smooth((t - 3.0) / 1.0)) - 9.0 * smooth((t - 4.1) / 0.6) * (1 - smooth((t - 5.0) / 0.8))
    legs = {}
    for s, sg in (("l", 1), ("r", -1)):
        piv = HEAD["foot_" + s]; Qf, ankle, Qb = foot_pose(s, piv, piv, 0.0, 6.0 * sg); legs[s] = (Qf, ankle, Qb, rot(Z, 6.0 * sg) @ X)
    def arms(W):
        out = {}; Pp = W["pelvis"] @ np.linalg.inv(REST["pelvis"])
        for s, sg in (("l", 1), ("r", -1)):                 # thumbs hooked in the belt at the front of the hips, elbows relaxed back and out
            wr = (Pp @ np.append(ue(12.0, -11.5 * sg, 103.5), 1))[:3]; pole = Pp[:3, :3] @ np.array([-0.92, 0.38 * sg, -0.05])
            hd = Pp[:3, :3] @ np.array([0.30, 0.22 * sg, -0.93]); hw = Pp[:3, :3] @ np.array([0.10, -1.0 * sg, 0.2])
            out.update(arm_ik(s, W, wr, pole, hd, hw, 0.5))
        return out
    return assemble(Qp, off, spine, legs, arms, look=look, nod=2.0 - 1.0 * smooth((t - 0.8) / 1.2) * (1 - smooth((t - 3.0) / 1.0)))
# ---------------------------------------------------------------- walk speed from the stance geometry (no sliding by construction)
dhb0 = HEAD["ball_l"][0] - HEEL["l"][0]
VW = (WP["xHeelStrike"] / 100.0 + dhb0 - WP["xBallToeOff"] / 100.0) * 100.0 / (WP["duty"] * WP["T"])
CLIPS = [("engineer_idle", pose_idle, 4.0, 0.0), ("engineer_walk", pose_walk, WP["T"], VW), ("engineer_wait", pose_wait, 6.0, 0.0)]
# ---------------------------------------------------------------- key, measure
for o in LOD: o.hide_viewport = False
ARM.animation_data_create(); REPORT = {"fps": FPS, "walkParams": WP, "heelContactRestCm": {s: [round(float(c), 3) for c in HEEL[s] * [100, -100, 100]] for s in "lr"}, "clips": {}}
ACTS = {}
for name, fn, dur, vel in CLIPS:
    N = int(round(dur * FPS)); act = bpy.data.actions.new(name); act.use_fake_user = True; ARM.animation_data.action = act
    if hasattr(ARM.animation_data, "action_slot") and act.slots: ARM.animation_data.action_slot = act.slots[0]
    prevq = {}; stretch_max = 0.0; fkW = {}
    for f in range(N + 1):
        D, off, St = fn((f % N) / FPS); stretch_max = max(stretch_max, max(St.values()) * 100.0); fkW[f] = fk(D, off)
        for n in NAMES:
            pb = ARM.pose.bones[n]; pb.rotation_mode = 'QUATERNION'; q = Matrix((ROT[n].T @ D.get(n, I3) @ ROT[n]).tolist()).to_quaternion()
            if n in prevq and q.dot(prevq[n]) < 0: q.negate()
            prevq[n] = q; pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.location = (ROT[n].T @ off).tolist() if n == "pelvis" else (0.0, 0.0, 0.0); pb.keyframe_insert("location", frame=f)
            pb.scale = (1, 1, 1); pb.keyframe_insert("scale", frame=f)
    for fc in (act.fcurves if hasattr(act, "fcurves") else [c for l in act.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves]):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    ACTS[name] = act; SC.frame_start, SC.frame_end = 0, N
    far = [0.0, 0, "", 0, 0, 0]; byp = {}; rad = []; lows = []; bmin = np.full(3, 1e9); bmax = np.full(3, -1e9); fkerr = 0.0; slide = {"l": [], "r": []}; prevP = None; lod_rad = [0.0, 0.0, 0.0]
    for f in range(N + 1):
        SC.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        AE = ARM.evaluated_get(dg)
        for n in NAMES: fkerr = max(fkerr, float(np.abs(np.array(AE.pose.bones[n].matrix) - fkW[f][n]).max()))
        for li, o in enumerate(LOD):
            me = o.evaluated_get(dg).to_mesh(); P = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", P); o.evaluated_get(dg).to_mesh_clear()
            P = P.reshape(-1, 3) * [100.0, -100.0, 100.0]; r = np.hypot(P[:, 0], P[:, 1]); lod_rad[li] = max(lod_rad[li], float(r.max()))
            if li == 0:
                if r.max() > far[0]: far[:] = [float(r.max()), f, VSHELL[int(r.argmax())]] + [round(float(c), 2) for c in P[int(r.argmax())]]
                for si, sn in enumerate(SHELLS): byp[sn] = max(byp.get(sn, 0.0), float(r[SIDX[si]].max()))
                rad.append(float(r.max()));lows.append(float(P[:, 2].min())); bmin = np.minimum(bmin, P.min(0)); bmax = np.maximum(bmax, P.max(0))
                if prevP is not None:
                    for s in "lr":
                        idx = BOOT[s]; a, b = prevP[idx], P[idx]; planted = (a[:, 2] < 0.2) & (b[:, 2] < 0.2)   # sole vertices touching the ground in both frames
                        if planted.any():
                            dx = (b[planted, 0] - a[planted, 0]) + vel / FPS; dy = b[planted, 1] - a[planted, 1]; dz = b[planted, 2] - a[planted, 2]
                            slide[s].append({"frame": f, "n": int(planted.sum()), "maxDriftCm": round(float(np.sqrt(dx * dx + dy * dy).max()), 4), "maxDzCm": round(float(np.abs(dz).max()), 4)})
                prevP = P
    loopErr = max(float(np.abs(fkW[0][n] - fkW[N][n]).max()) for n in NAMES) * 100.0
    REPORT["clips"][name] = {"frames": N + 1, "durationS": round(N / FPS, 4), "loop": True, "lastFrameEqualsFirstCm": round(loopErr, 6),
                             "travelSpeedCmPerS": round(vel, 3), "strideCm": round(vel * dur, 3) if vel else 0.0,
                             "maxRadialCmLOD0": round(max(rad), 3), "maxRadialCmPerLOD": [round(x, 3) for x in lod_rad], "maxRadialFrame": int(np.argmax(rad)), "farthestVertexLOD0": {"radialCm": round(far[0], 3), "frame": far[1], "part": far[2], "posCm": far[3:]}, "maxRadialCmByPart": {k: round(v, 3) for k, v in byp.items()},
                             "boundsMinCm": [round(float(x), 3) for x in bmin], "boundsMaxCm": [round(float(x), 3) for x in bmax], "lowestPointCm": round(min(lows), 3),
                             "ikStretchMaxCm": round(stretch_max, 4), "fkVsBlenderMaxErrM": fkerr,
                             "footSlide": {s: {"plantedFramePairs": len(slide[s]), "maxDriftCm": max([x["maxDriftCm"] for x in slide[s]], default=0.0),
                                               "maxDzCm": max([x["maxDzCm"] for x in slide[s]], default=0.0)} for s in "lr"},
                             "radialPerFrameCm": [round(x, 3) for x in rad], "footSlidePairs": slide}
    if vel:                                                  # pairs fully inside the flat-foot window (no heel / ball rolling): pure ground slip
        for s, o in (("l", 0.0), ("r", 0.5)):
            fl = [x["maxDriftCm"] for x in slide[s] if all(WP["heelRocker"] <= ((ff / N - o) % 1.0) <= WP["flatEnd"] for ff in (x["frame"] - 1, x["frame"]))]
            REPORT["clips"][name]["footSlide"][s]["flatPhasePairs"] = len(fl); REPORT["clips"][name]["footSlide"][s]["flatPhaseMaxDriftCm"] = max(fl, default=None)
    print("G006_ANIM", name, {k: v for k, v in REPORT["clips"][name].items() if k != "radialPerFrameCm"}, flush=True)
ARM.animation_data.action = None
for n in NAMES:
    pb = ARM.pose.bones[n]; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
SC.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "Engineer_anim.blend"), compress=True)
json.dump(REPORT, open(os.path.join(OUT, "data", "anim-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("G006_ANIM_OK", flush=True)

import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("            on[:pts[0][0]] = -1; tr[k] = (T, on, pts[0][0])\n",
'''            for a_, b_ in (RETIME[k]):                                                            # R2: one even run along the same path between two contacts instead of a stop at every station (no part moves in these spans)
                fr = list(range(a_, b_ + 1)); W_ = np.array([hp(T[p], H['hand_' + k]) for p in fr]); s_ = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(W_, axis=0), axis=1))]; T0 = T[a_:b_ + 1].copy()
                for i_, p in enumerate(fr):
                    want = s_[-1] * ease(i_ / float(len(fr) - 1)); j_ = int(np.clip(np.searchsorted(s_, want) - 1, 0, len(fr) - 2)); u_ = (want - s_[j_]) / max(s_[j_ + 1] - s_[j_], 1e-9); T[p] = lerpM(T0[j_], T0[j_ + 1], float(np.clip(u_, 0, 1)), 0.0, H['hand_' + k])
            on[:pts[0][0]] = -1; tr[k] = (T, on, pts[0][0])
''')
rep("    def half(closing):\n", "    RETIME = {'r': [(138, 147), (156, 170)], 'l': []}\n    def half(closing):\n")
# local refinement of the elbow after the dynamic programme
rep("        for p in range(NF - 1, -1, -1): POLE[k][p] = PV[k][p, a]; a = int(back[p, a])\n",
    "        for p in range(NF - 1, -1, -1): POLE[k][p] = PV[k][p, a]; a = int(back[p, a])\n"
    "    for p in range(NF):                                                                       # R2: the chosen elbow is then moved within +-10 deg of swivel to the least cost of its own frame (the 24 directions of the search are 15 deg apart)\n"
    "        _, _, _, cand0, _ = frame_pose(p, {k: POLE[k][p] for k in 'lr'}, hard=True)\n"
    "        for k in 'lr':\n"
    "            c0 = cand0[k][0]; u_ = nz(c0['wr'] - c0['sh']); best_ = (arm_cost(c0, k, MECH[p]), POLE[k][p])\n"
    "            for d_ in (-10.0, -7.5, -5.0, -2.5, 2.5, 5.0, 7.5, 10.0):\n"
    "                pv_ = Rot(u_, d_) @ POLE[k][p]; c_ = rig.arm(k, c0['sh'], c0['Mh'], pv_); v_ = arm_cost(c_, k, MECH[p])\n"
    "                if v_ < best_[0] - 1e-6: best_ = (v_, pv_)\n"
    "            POLE[k][p] = best_[1]\n")
rep("    def frame_pose(p, pole=None):", "    def frame_pose(p, pole=None, hard=False):")
rep("pv = (math.cos(a) * e1 + math.sin(a) * e2) if pole is None else nz(pv0) * (1 - wq) + nz(pole[k]) * wq", "pv = (math.cos(a) * e1 + math.sin(a) * e2) if pole is None else (nz(pole[k]) if hard else nz(pv0) * (1 - wq) + nz(pole[k]) * wq)")
rep("                if pole is not None and SOFT[k][p] > 0:", "                if pole is not None and not hard and SOFT[k][p] > 0:")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')
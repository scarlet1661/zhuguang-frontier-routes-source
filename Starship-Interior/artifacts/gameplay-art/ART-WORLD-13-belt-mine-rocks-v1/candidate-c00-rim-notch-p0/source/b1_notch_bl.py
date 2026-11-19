# MAIN669 C00 rim notch (Claude). Engineering MineMouth.blend read only; belt_C00 hidden and rebuilt from the RockMain FBX at the C00 row (site m).
# A wedge prism (two planes through a notch line) is subtracted from C00 at the upper-right rim that meets black sky (exact boolean, so every new face
# lies inside the original envelope). The notch line is slanted along the rim tangent by theta so one break face turns towards the camera and the other
# away; its edge with the rim can then cover part of the far face. Mode 'scan': try every candidate, ray cast a rim window, report sky / face / overlap
# pixels. Mode 'final': build the chosen candidate, ray cast the full 1280x720 frame before / after, write the triangulated result (site m) with per-corner
# normals (flat on the break faces, original normals interpolated elsewhere) and UVs.
# Usage: run_bl.ps1 -Blend MineMouth.blend -Script b1_notch_bl.py -ScriptArgs "<survey dir>|<rock fbx>|<params json>|<out dir>|scan|final"
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SV, FBX, PRMJ, OUT, MODE = A[:5]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); SC = bpy.context.scene
S = json.load(open(os.path.join(SV, 'survey.json'))); row = S['row']; AX = np.stack([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']], 0); LC = np.array(row['locationUeCm']); SCL = row['scale']
cam = S['camera']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
ID = np.load(os.path.join(SV, 'idmap.npz'), allow_pickle=True); NAME0 = ID['NAME']; PT0 = ID['PT']; X0, Y0, X1, Y1 = [int(v) for v in ID['box']]
d = K.read(FBX); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; av = lambda n: K.value(n.props[0])
VR = av(g.one('Vertices')).reshape(-1, 3); P = av(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3)
ln = g.one('LayerElementNormal'); NC = av(ln.one('Normals')).reshape(-1, 3)[av(ln.one('NormalsIndex'))]; lu = g.one('LayerElementUV'); UC = av(lu.one('UV')).reshape(-1, 2)[av(lu.one('UVIndex'))]
W = (LC + VR[:, [1, 0, 2]] * SCL @ AX) / 100.0                                   # site m
NCs = NC[:, [1, 0, 2]] @ AX; NCs = (NCs / np.linalg.norm(NCs, axis=1)[:, None]).reshape(-1, 3, 3); UCs = UC.reshape(-1, 3, 2)
def mk(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in V], [], [tuple(map(int, f)) for f in F]); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
bpy.data.objects['belt_C00'].hide_render = True; bpy.data.objects['belt_C00'].hide_viewport = True
ROCK = mk('C00_before', W, T); bpy.context.view_layer.update()
bv0 = BVHTree.FromPolygons([B(v) for v in W], [tuple(map(int, t)) for t in T])
def bary(p, tri):
    v0, v1, v2 = tri[1] - tri[0], tri[2] - tri[0], p - tri[0]; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; dn = d00 * d11 - d01 * d01
    b = (d11 * d20 - d01 * d21) / dn; c = (d00 * d21 - d01 * d20) / dn; return np.clip(np.array([1 - b - c, b, c]), 0, 1)
def orig_at(p):                                                                 # nearest original surface point: face, weights, normal, uv, distance
    loc, nrm, fi, dist = bv0.find_nearest(Vector(B(p))); q = np.array(B(loc)); w = bary(q, W[T[fi]]); n = (NCs[fi] * w[:, None]).sum(0); return fi, w, n / np.linalg.norm(n), (UCs[fi] * w[:, None]).sum(0), dist
def ray(x, y):
    dr = FW + RT * ((x + 0.5 - 640) / FPX) - UP * ((y + 0.5 - 360) / FPX); return dr / np.linalg.norm(dr)
def rim_frame(c):
    if c.get('edge', 'right') == 'top':                                         # top edge: topmost C00 pixel of column cx (engineering MAIN669 positions)
        cx = c['cx']; col = np.where(NAME0[:, cx - X0] == 'C00')[0]; yt = int(col.min()) + Y0; xr, cy = cx, yt; Sp = PT0[yt - Y0, cx - X0]
        pts = np.array([(xx + 0.5, np.where(NAME0[:, xx - X0] == 'C00')[0].min() + Y0 + 0.5) for xx in range(cx - 6, cx + 7)])
        tv = pts[-1] - pts[0]; tv /= np.linalg.norm(tv); ov = np.array([tv[1], -tv[0]])
        if ov[1] > 0: ov = -ov                                                  # outward = up (sky side)
    else:
        cy = c['cy']; r = np.where(NAME0[cy - Y0] == 'C00')[0]; xr = int(r.max()) + X0; Sp = PT0[cy - Y0, xr - X0]
        pts = np.array([(np.where(NAME0[yy - Y0] == 'C00')[0].max() + X0 + 0.5, yy + 0.5) for yy in range(cy - 6, cy + 7)])
        tv = pts[-1] - pts[0]; tv /= np.linalg.norm(tv); ov = np.array([tv[1], -tv[0]])
        if ov[0] < 0: ov = -ov                                                  # outward = to the right (sky side)
    c['_rim'] = [int(xr), int(cy)]
    f = Sp - E; f /= np.linalg.norm(f); u = RT * ov[0] - UP * ov[1]; u -= f * (u @ f); u /= np.linalg.norm(u); t = np.cross(f, u)
    return xr, Sp, f, u, t, ov
def wedge(c):
    xr, Sp, f, u, t, ov = rim_frame(c); dd = c['d']; th = math.radians(c['theta']); bA, bB = math.radians(c['bA']), math.radians(c['bB'])
    Q = Sp - u * dd; L = f * math.cos(th) + t * math.sin(th); L /= np.linalg.norm(L); up = u - L * (u @ L); up /= np.linalg.norm(up); tp = np.cross(L, up)
    H = 4 * dd + 60.0; Ls = 420.0; a = Q + H * (up - math.tan(bA) * tp); b = Q + H * (up + math.tan(bB) * tp)
    sec = [Q, a, b]; V = [p - L * Ls for p in sec] + [p + L * Ls for p in sec]; F = [(0, 2, 1), (3, 4, 5), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]
    nA = np.cross(L, a - Q); nA /= np.linalg.norm(nA); nB = np.cross(L, b - Q); nB /= np.linalg.norm(nB)
    ctr = (a + b) / 2
    if (ctr - Q) @ nA < 0: nA = -nA                                             # break-face outward normal points into the removed wedge
    if (ctr - Q) @ nB < 0: nB = -nB
    return dict(V=np.array(V), F=F, Q=Q, L=L, nA=nA, nB=nB, S=Sp, f=f, u=u, t=t, xr=xr, ov=ov.tolist())
def cut(c, keep=False):
    w = wedge(c); co = mk('cutter', w['V'], w['F']); bm = bmesh.new(); bm.from_mesh(co.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(co.data); bm.free()
    ob = mk('C00_work', W, T); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    m = ob.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = co; co.hide_render = True; co.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    V = np.array([B(v.co) for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    bpy.data.objects.remove(ob); bpy.data.objects.remove(co)
    # outward orientation in site frame: compare with nearest original normal for faces far from the cut planes
    cen = V[F].mean(1); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(fn, axis=1); fn /= np.maximum(ar, 1e-12)[:, None]
    lab = np.zeros(len(F), np.int8)
    for k, nk in ((1, 'nA'), (2, 'nB')):
        dist = (cen - w['Q']) @ w[nk]; lab[(np.abs(dist) < 0.05) & (np.abs(fn @ w[nk]) > 0.999)] = k
    # orient: break faces must agree with their outward plane normal
    s = np.sign(np.concatenate([fn[lab == 1] @ w['nA'], fn[lab == 2] @ w['nB']]).mean()) if (lab > 0).any() else 1.0
    if s < 0: F = F[:, [0, 2, 1]]; fn = -fn
    return w, V, F, lab, fn, ar
def place(V, F, name):
    ob = mk(name, V, F); bpy.context.view_layer.update(); return ob
def cast(x0, y0, x1, y1, obj_names_hide):
    dg = bpy.context.evaluated_depsgraph_get(); H, Wd = y1 - y0, x1 - x0
    NM = np.full((H, Wd), '', dtype=object); FI = np.full((H, Wd), -1, np.int32); PT = np.zeros((H, Wd, 3)); DP = np.zeros((H, Wd)); NN = np.zeros((H, Wd, 3))
    for y in range(y0, y1):
        for x in range(x0, x1):
            dr = ray(x, y); h = SC.ray_cast(dg, Vector(B(E)), Vector(B(dr)), distance=20000.0)
            if h[0]:
                p = np.array(B(h[1])); NM[y - y0, x - x0] = h[4].name; PT[y - y0, x - x0] = p; DP[y - y0, x - x0] = (p - E) @ dr; NN[y - y0, x - x0] = B(h[2])
                if h[4].name.startswith('C00_'): FI[y - y0, x - x0] = h[3]
    return NM.astype(str), FI, PT, DP, NN
def metrics(NMb, NMa, FIa, DPa, lab, box):
    Cb = NMb == 'C00_before'; Ca = NMa == 'C00_after'; sky_new = Cb & (NMa == ''); L = np.where(Ca & (FIa >= 0), lab[np.maximum(FIa, 0)], -1)
    res = {'skyNewPx': int(sky_new.sum()), 'faceA_px': int((L == 1).sum()), 'faceB_px': int((L == 2).sum()), 'otherRevealedPx': int((Cb & ~Ca & (NMa != '')).sum())}
    if sky_new.any():
        ys, xs = np.where(sky_new); res['skyBox'] = [int(xs.min() + box[0]), int(ys.min() + box[1]), int(xs.max() + box[0]), int(ys.max() + box[1])]
    occ = {}; H, Wd = L.shape
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        for y in range(max(0, -dy), H - max(0, dy)):
            for x in range(max(0, -dx), Wd - max(0, dx)):
                a, b = L[y, x], L[y + dy, x + dx]
                if a in (1, 2) and b >= 0 and b != a and DPa[y + dy, x + dx] < DPa[y, x] - 3.0:   # neighbour nearer by > 3 m covers this break face
                    key = '%s_covers_%s' % ({0: 'rim', 1: 'A', 2: 'B'}[int(b)], {1: 'A', 2: 'B'}[int(a)]); occ[key] = occ.get(key, 0) + 1
    res['coverEdges'] = occ; return res
PRM = json.load(open(PRMJ, encoding='utf-8'))
if MODE == 'scan':
    bx = PRM['window']; ROCK.name = 'C00_before'; NMb, _, _, _, _ = cast(*bx, []); ROCK.hide_render = True; ROCK.hide_viewport = True; out = []
    for c in PRM['candidates']:
        t0 = time.time(); w, V, F, lab, fn, ar = cut(c); ob = place(V, F, 'C00_after'); NMa, FIa, PTa, DPa, _ = cast(*bx, []); m = metrics(NMb, NMa, FIa, DPa, lab, bx)
        bv = V[np.unique(F[lab > 0])] if (lab > 0).any() else V[:1]; fa = [orig_at(p)[4] for p in bv]; print('DBG retreat', len(bv), [round(float(x), 2) for x in fa[:8]], np.round(bv[:2], 2).tolist(), flush=True)
        m.update({'cand': c, 'tris': int(len(F)), 'breakTris': {'A': int((lab == 1).sum()), 'B': int((lab == 2).sum())}, 'facesTowardCamera': {'A': round(float(-(w['nA'] @ w['f'])), 3), 'B': round(float(-(w['nB'] @ w['f'])), 3)},
                  'maxRetreatM': round(float(max(fa)), 2), 'sec': round(time.time() - t0, 1)}); out.append(m); print('CAND', json.dumps(m), flush=True)
        bpy.data.objects.remove(ob)
    json.dump(out, open(os.path.join(OUT, 'scan.json'), 'w'), indent=1); print('SCAN_OK')
else:
    c = PRM['final']; w, V, F, lab, fn, ar = cut(c)
    # per-corner normals and UVs
    NCa = np.zeros((len(F), 3, 3)); UVa = np.zeros((len(F), 3, 2)); fiS, wS, nS, uvS, _ = orig_at(w['S'])
    for k, f in enumerate(F):
        if lab[k]:
            n = w['nA'] if lab[k] == 1 else w['nB']; e1 = np.cross(n, w['L']); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
            NCa[k] = n; UVa[k] = [uvS + 1.8343727e-3 * np.array([(V[v] - w['Q']) @ e1, (V[v] - w['Q']) @ e2]) for v in f]
        else:
            for j, v in enumerate(f): _, _, n, uv, _ = orig_at(V[v]); NCa[k, j] = n; UVa[k, j] = uv
    # retreat from the old surface (= old collision): break-face vertices all lie on the old surface, so sample the break triangles on a 12-step grid
    G_ = [(i / 12, j / 12) for i in range(13) for j in range(13 - i)]; smp = np.array([t[0] + a * (t[1] - t[0]) + b * (t[2] - t[0]) for t in V[F[lab > 0]] for a, b in G_])
    rd = np.array([orig_at(p)[4] for p in smp]); deep = smp[rd.argmax()]; retreat = rd; brk = np.unique(F[lab > 0])
    print('RETREAT max %.2f m at %s' % (rd.max(), np.round(deep, 2).tolist()), flush=True)
    np.savez_compressed(os.path.join(OUT, 'after_mesh.npz'), V=V, F=F, LAB=lab, NC=NCa, UV=UVa, RET=retreat, DEEP=deep, W0=W, T0=T, Q=w['Q'], L=w['L'], nA=w['nA'], nB=w['nB'], S=w['S'], f=w['f'], u=w['u'], t=w['t'])
    full = (0, 0, 1280, 720)
    NMb, FIb, PTb, DPb, NNb = cast(*full, []); ROCK.hide_render = True; ROCK.hide_viewport = True
    ob = place(V, F, 'C00_after'); NMa, FIa, PTa, DPa, NNa = cast(*full, [])
    np.savez_compressed(os.path.join(OUT, 'frames.npz'), NMb=NMb, FIb=FIb, PTb=PTb, DPb=DPb, NNb=NNb, NMa=NMa, FIa=FIa, PTa=PTa, DPa=DPa, NNa=NNa)
    m = metrics(NMb[Y0:Y1, X0:X1], NMa[Y0:Y1, X0:X1], FIa[Y0:Y1, X0:X1], DPa[Y0:Y1, X0:X1], lab, (X0, Y0))
    m.update({'cand': c, 'tris': int(len(F)), 'breakTris': {'A': int((lab == 1).sum()), 'B': int((lab == 2).sum())}, 'facesTowardCamera': {'A': round(float(-(w['nA'] @ w['f'])), 3), 'B': round(float(-(w['nB'] @ w['f'])), 3)},
              'maxRetreatM': round(float(retreat.max()), 3), 'breakVertices': int(len(brk)), 'rimPixel': c['_rim'], 'imageOutward': w['ov']})
    json.dump(m, open(os.path.join(OUT, 'final.json'), 'w'), indent=1); print('FINAL_OK', json.dumps(m))

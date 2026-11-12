# ART-SHIP-C03 candidate-p8-interior-material (Claude, MAIN471): step 2 - the one 2048 texture set (BaseColor sRGB, DirectX Normal, ORM).
# As P7: every texel is rasterised from UV0 back to the frozen surface; its value is a function of the UE point, the face normal, the frozen slot and
# the frozen piece. Protected faces (Interior mat_0003 = three screens + supports) keep their source UV0 and are not rasterised at all.
# No text, no markings, no openings, no buttons, no emission. Usage: python p8_tex.py <work dir> <attempt tag>
import sys, os, json, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p8_common as C
WORK, TAG = sys.argv[1], sys.argv[2]; RES = 2048; ATTEMPT = 2 if TAG.endswith('2') else 1
# ------------------------------------------------------------------ the look: sRGB base colour, roughness, metallic per surface class
LOOK = {'deck':      ((0.205, 0.215, 0.225), 0.80, 0.0),   # medium-dark grey non-slip coating
        'bayfloor':  ((0.230, 0.240, 0.250), 0.78, 0.0),   # bay floor pans, same coating family
        'liner':     ((0.400, 0.385, 0.360), 0.82, 0.0),   # warm low-reflectance lining
        'ceiling':   ((0.500, 0.485, 0.460), 0.84, 0.0),   # lining overhead
        'kick':      ((0.280, 0.270, 0.255), 0.74, 0.0),   # lining kick band (deck to 30 cm)
        'bulkhead':  ((0.370, 0.360, 0.340), 0.78, 0.0),   # bulkheads and airlock walls: lining family, a step darker
        'reveal':    ((0.200, 0.190, 0.180), 0.80, 0.0),   # windshield reveal: dark, low glare
        'seat':      ((0.120, 0.120, 0.130), 0.90, 0.0),   # pilot seat
        'console':   ((0.165, 0.175, 0.185), 0.55, 0.0),   # console body (the screens are protected, not here)
        'riser':     ((0.190, 0.200, 0.210), 0.70, 0.0),   # flight-deck front walls
        'equip':     ((0.660, 0.680, 0.680), 0.50, 0.0),   # equipment coating: cooling cabinets, drive service units, parts store
        'base':      ((0.120, 0.130, 0.140), 0.62, 0.0),   # dark equipment base
        'bay':       ((0.600, 0.620, 0.610), 0.62, 0.0),   # insulated bay walls / roofs
        'baypanel':  ((0.560, 0.580, 0.585), 0.48, 0.0),   # bay service panels
        'coolpanel': ((0.540, 0.560, 0.570), 0.46, 0.0),   # cooling cabinet service panels
        'pad':       ((0.080, 0.085, 0.090), 0.92, 0.0),   # robot home pad: dark rubber
        'metal':     ((0.560, 0.570, 0.580), 0.34, 1.0)}   # metal edge guards / nosings / panel frames
WEAR_GAIN, WEAR_ROUGH, CHIP_BASE, CHIP_LOW_ONLY = 0.16, 0.16, 0.84, False
if ATTEMPT == 2:                                          # attempt 1 read: deck lighter than before, panel chips ragged all round, bays as light as the cabinets
    LOOK.update({'deck': ((0.165, 0.172, 0.180), 0.84, 0.0), 'bayfloor': ((0.190, 0.198, 0.206), 0.82, 0.0), 'bay': ((0.550, 0.565, 0.555), 0.64, 0.0), 'baypanel': ((0.500, 0.520, 0.530), 0.50, 0.0)})
    WEAR_GAIN, WEAR_ROUGH, CHIP_BASE, CHIP_LOW_ONLY = 0.06, 0.06, 0.90, True
RINGS_LINER = [-1300.0, -970.0, -710.0, -450.0, -200.0, 150.0, 400.0, 650.0]
DECK_X = [-1400.0 + 150.0 * k for k in range(16)]; DECK_Y = [-140.0, 140.0]
GROOVE = {'deck': (1.2, 0.3, 0.40), 'liner': (1.5, 0.4, 0.30)}            # half width cm, depth cm, dark line strength
HATCH = [(-905.0, -615.0), (-535.0, -245.0)]
def cat_of(mesh, piece):
    if mesh == 'SM_C03_Deck': return 'stair' if piece.startswith('stair_') else 'deck'
    if mesh.startswith('SM_C03_Cooling'): return 'coolpanel' if piece.endswith('_service_panel') else 'cabinet'
    for pre, c in (('inner_liner', 'liner'), ('bulkhead_', 'bulkhead'), ('airlock_wall', 'airlock'), ('riser_', 'riser'), ('pilot_seat', 'seat'), ('instrument_console', 'console'), ('windshield_reveal', 'reveal'),
                   ('parts_store', 'equipunit'), ('drive_service_unit', 'equipunit'), ('robot_home_pad', 'pad'), ('instrument_', 'protected')):
        if piece.startswith(pre): return c
    if piece.startswith('cold_'): return 'bayfloor' if piece.endswith('_floor_pan') else 'baypanel' if piece.endswith('_service_panel') else 'bay'
    raise KeyError(piece)
M = [C.load(n) for n in C.SRC]
for m in M:
    m['uv'] = np.load(os.path.join(WORK, 'uv0_%s.npy' % m['name'])); m['cat'] = [cat_of(m['name'], p) for p in m['piece']]
    assert all((c == 'protected') == bool(pr) for c, pr in zip(m['cat'], m['protected'])), 'protected rule and piece names disagree'
    lo, hi = {}, {}
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        Q = m['V'][m['corner'][s:e + 1]] * [1, -1, 1]; p = m['piece'][f]; lo[p] = np.minimum(lo.get(p, Q.min(0)), Q.min(0)); hi[p] = np.maximum(hi.get(p, Q.max(0)), Q.max(0))
    m['plo'], m['phi'] = lo, hi
# ------------------------------------------------------------------ rasterise UV0 (non-protected faces only)
FACE = np.full((RES, RES), -1, np.int32); MESH = np.full((RES, RES), -1, np.int8); TRI = np.zeros((RES, RES, 3), np.int64); BAR = np.zeros((RES, RES, 3)); MINB = np.zeros((RES, RES))
overlap = 0; gface = 0; TRIS = []
for mi, m in enumerate(M):
    for f, (s, e) in enumerate(zip(m['starts'], m['ends'])):
        if m['protected'][f]: continue
        cs = np.arange(s, e + 1)
        for k in range(1, len(cs) - 1): TRIS.append((mi, gface + f, cs[0], cs[k], cs[k + 1]))
    m['faceOffset'] = gface; gface += len(m['ends'])
for (mi, gf, a, b, c) in TRIS:
    uv = M[mi]['uv'][[a, b, c]]; px = uv[:, 0] * RES; py = (1 - uv[:, 1]) * RES
    x0, x1 = int(max(0, math.floor(px.min() - .5))), int(min(RES - 1, math.ceil(px.max() + .5))); y0, y1 = int(max(0, math.floor(py.min() - .5))), int(min(RES - 1, math.ceil(py.max() + .5)))
    if x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
    d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
    if abs(d) < 1e-12: continue
    l0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / d; l1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / d; l2 = 1 - l0 - l1
    mb = np.minimum(np.minimum(l0, l1), l2); ins = mb >= -1e-9
    if not ins.any(): continue
    sub = (slice(y0, y1 + 1), slice(x0, x1 + 1)); F = FACE[sub]; taken = F >= 0
    overlap += int(((F != gf) & taken & (MINB[sub] > 1e-3) & (mb > 1e-3)).sum())
    w = ins & (~taken | (mb > MINB[sub])); F[w] = gf; MESH[sub][w] = mi; MINB[sub][w] = mb[w]
    T = TRI[sub]; T[w] = (a, b, c); B = BAR[sub]; B[w, 0] = l0[w]; B[w, 1] = l1[w]; B[w, 2] = l2[w]
cov = FACE >= 0; ys, xs = np.nonzero(cov); n = len(ys); print('covered texels', n, round(n / RES / RES, 4), 'overlap', overlap)
# ------------------------------------------------------------------ per texel: UE point, normal, frame, class, piece box
P = np.zeros((n, 3)); N = np.zeros((n, 3)); TU = np.zeros((n, 3)); TV = np.zeros((n, 3)); CAT = np.empty(n, object); PLO = np.zeros((n, 3)); PHI = np.zeros((n, 3)); MID = MESH[ys, xs]; GF = FACE[ys, xs]; PIECE = np.empty(n, object)
for mi, m in enumerate(M):
    sel = np.nonzero(MID == mi)[0]
    if not len(sel): continue
    tri = TRI[ys[sel], xs[sel]]; bar = BAR[ys[sel], xs[sel]]; Pt = m['V'][m['corner'][tri]]; P[sel] = (Pt * bar[..., None]).sum(1); N[sel] = (m['NC'][tri] * bar[..., None]).sum(1)
    U = m['uv'][tri]; e1 = Pt[:, 1] - Pt[:, 0]; e2 = Pt[:, 2] - Pt[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    TU[sel] = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; TV[sel] = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
    f = GF[sel] - m['faceOffset']; CAT[sel] = np.array(m['cat'], object)[f]; pc = np.array(m['piece'], object)[f]; PIECE[sel] = pc
    PLO[sel] = np.array([m['plo'][p] for p in pc]); PHI[sel] = np.array([m['phi'][p] for p in pc])
MIR = np.array([1, -1, 1]); P *= MIR; N *= MIR; TU *= MIR; TV *= MIR; N /= np.linalg.norm(N, axis=1, keepdims=True)     # everything in UE cm from here on
def _h(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791) ^ (seed * 2654435761)
    h = h & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; h = h ^ (h >> 16); return (h & 0xFFFFFF) / float(0x1000000)
def vnoise(Q, scale, seed):
    q = Q / scale; i = np.floor(q); f = q - i; u = f * f * (3 - 2 * f); i = i.astype(np.int64); acc = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); acc = acc + w * _h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return acc
lin = lambda c: np.where(np.asarray(c) <= 0.04045, np.asarray(c) / 12.92, ((np.asarray(c) + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
# surface role per texel (a class may split by height / facing)
ROLE = np.empty(n, object); X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
for c in ('deck', 'stair', 'bayfloor', 'bay', 'baypanel', 'coolpanel', 'seat', 'console', 'reveal', 'riser', 'pad'): ROLE[CAT == c] = {'stair': 'deck'}.get(c, c)
s = CAT == 'liner'; ROLE[s] = np.where(N[s, 2] < -0.5, 'ceiling', np.where(Z[s] < 0.0, 'kick', 'liner'))
s = np.isin(CAT, ['bulkhead', 'airlock']); ROLE[s] = np.where(Z[s] < 0.0, 'kick', 'bulkhead')
s = np.isin(CAT, ['cabinet', 'equipunit']); ROLE[s] = np.where(Z[s] < -15.0, 'base', 'equip')
assert not any(r is None for r in ROLE), 'unclassified texels'
base = np.array([LOOK[r][0] for r in ROLE]); BC = lin(base); RO = np.array([LOOK[r][1] for r in ROLE]); ME = np.array([LOOK[r][2] for r in ROLE]); AOF = np.ones(n); HG = np.zeros((n, 3)); METAL = np.zeros(n)
# broad quiet variation on painted surfaces (3 m), roughness drift
lf = vnoise(P, 300.0, 3) * 2 - 1; BC *= (1 + 0.02 * lf)[:, None]; RO += 0.03 * (vnoise(P, 140.0, 5) * 2 - 1)
# joints: deck plates (transverse every 150 cm + two longitudinal), lining rings and one dado seam
def groove(mask, axis, pos, key):
    hw, depth, dark = GROOVE[key]; d = np.abs(P[:, axis] - pos); c = np.clip(1 - d / hw, 0, 1) * mask
    if not c.any(): return
    HG[:, axis] += 2 * depth * c / hw * np.sign(P[:, axis] - pos); global AOF, BC; AOF = AOF * (1 - 0.4 * c); BC = BC * (1 - dark * c)[:, None]
deckTop = (CAT == 'deck') & (N[:, 2] > 0.7)
for x in DECK_X: groove(deckTop, 0, x, 'deck')
for y in DECK_Y: groove(deckTop, 1, y, 'deck')
walls = (CAT == 'liner') & (np.abs(N[:, 2]) < 0.5)
for x in RINGS_LINER: groove((CAT == 'liner'), 0, x, 'liner')
groove(walls, 2, 120.0, 'liner')
# traffic wear on the deck coating: polished, lighter, smoother along the walk lines and at the existing work positions
PATHS = [((-1100, 200), (-60, 200), 45), ((-1100, -285), (-60, -285), 70), ((-60, 197), (160, 200), 45), ((-60, -285), (60, -290), 55), ((60, -290), (230, -290), 45), ((160, 200), (300, 60), 45), ((300, 60), (460, 0), 50),
         ((460, 0), (660, 0), 45), ((660, 0), (840, 0), 45), ((-1340, -215), (-1100, -285), 45), ((-1340, 215), (-1100, 200), 45)]
SPOTS = [(-330, 220, 55), (-850, 220, 55), (-1340, -215, 55), (-1340, 215, 55), (230, -290, 50), (60, -290, 55), (-760, -340, 80), (160, 200, 60)] + [(x, 160, 50) for x in (-200, -460, -720, -980)]
def seg_d(Q, a, b):
    a = np.array(a, float); b = np.array(b, float); d = b - a; t = np.clip(((Q - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(Q - (a + t[:, None] * d), axis=1)
wd = np.nonzero(CAT == 'deck')[0]; q = P[wd, :2]; wear = np.zeros(len(wd))
for a, b, w in PATHS: wear = np.maximum(wear, np.clip(1 - seg_d(q, a, b) / w, 0, 1))
for x, y, r in SPOTS: wear = np.maximum(wear, np.clip(1 - np.hypot(q[:, 0] - x, q[:, 1] - y) / r, 0, 1))
wear *= np.clip(0.55 + 0.9 * (vnoise(P[wd], 35.0, 9) - 0.5), 0, 1) * (N[wd, 2] > 0.7)
BC[wd] *= (1 + WEAR_GAIN * wear)[:, None]; RO[wd] -= WEAR_ROUGH * wear; WEAR = {'deckWornTexels': int((wear > 0.2).sum())}
# metal edges that exist: stair nosings + flight-deck lip, bulkhead / airlock door jambs, panel frames, cabinet front corners
st = np.nonzero(np.isin(CAT, ['stair']) | ((CAT == 'deck') & (PIECE == 'flight_deck_0')))[0]
top = N[st, 2] > 0.7; front = N[st, 0] < -0.7; nose = (top & (P[st, 0] - PLO[st, 0] < 4.0)) | (front & (PHI[st, 2] - P[st, 2] < 3.0)); METAL[st[nose]] = 1
def opening_guard(idx, rects, depth=5.0):
    q = P[idx]; g = np.zeros(len(idx))
    for (y0, y1, z1) in rects:
        inside_y = (q[:, 1] > y0 - depth) & (q[:, 1] < y1 + depth) & (q[:, 2] < z1 + depth); near = np.minimum.reduce([np.abs(q[:, 1] - y0), np.abs(q[:, 1] - y1), np.where(q[:, 1] > y0 - depth, np.abs(q[:, 2] - z1), 1e9)])
        g = np.maximum(g, (inside_y & (near < depth)).astype(float))
    return g
bh = np.nonzero(CAT == 'bulkhead')[0]; aft = P[bh, 0] < -600; g = np.zeros(len(bh))
g[aft] = opening_guard(bh[aft], [(142, 252, 180)]); g[~aft] = opening_guard(bh[~aft], [(-340, -230, 180), (142, 252, 180)]); METAL[bh[g > 0]] = 1
al = np.nonzero(CAT == 'airlock')[0]; qa = P[al]; ga = (np.minimum(np.abs(qa[:, 0] - 105), np.abs(qa[:, 0] - 215)) < 5) & (qa[:, 0] > 100) & (qa[:, 0] < 220) & (qa[:, 2] < 185) | ((np.abs(qa[:, 2] - 180) < 5) & (qa[:, 0] > 100) & (qa[:, 0] < 220)); METAL[al[ga]] = 1
for c, fw in (('baypanel', 2.5), ('coolpanel', 3.0)):
    s = np.nonzero(CAT == c)[0]; q = P[s]; lo, hi = PLO[s], PHI[s]; e = np.minimum.reduce([q[:, 0] - lo[:, 0], hi[:, 0] - q[:, 0], q[:, 2] - lo[:, 2], hi[:, 2] - q[:, 2]]); METAL[s[e < fw]] = 1
cb = np.nonzero(CAT == 'cabinet')[0]; q = P[cb]; frontc = q[:, 1] < PLO[cb, 1] + 0.5; corner = np.minimum(q[:, 0] - PLO[cb, 0], PHI[cb, 0] - q[:, 0]) < 2.5; METAL[cb[frontc & corner & (q[:, 2] > -15)]] = 1
# screens on the cooling service panels (MAIN463, 54 x 27 at X -271.2 / -791.2, Z 120): plain, no frame, no wear
scr = np.zeros(n, bool); cp = np.nonzero(CAT == 'coolpanel')[0]
for x0 in (-271.2, -791.2): scr[cp[(np.abs(P[cp, 0] - x0) <= 29) & (np.abs(P[cp, 2] - 120) <= 15.5)]] = True
METAL[scr] = 0
# chipped coating only beside service positions: panel frames (bay + cooling), cabinet front corners, door jambs
chip_n = vnoise(P, 2.2, 21) * 0.7 + vnoise(P, 0.8, 23) * 0.3; near = np.zeros(n)
for c in ('baypanel', 'coolpanel'):
    s = np.nonzero(CAT == c)[0]; q = P[s]; lo, hi = PLO[s], PHI[s]; e = np.minimum.reduce([q[:, 0] - lo[:, 0], hi[:, 0] - q[:, 0], q[:, 2] - lo[:, 2], hi[:, 2] - q[:, 2]]); low = q[:, 2] - lo[:, 2] < 40
    near[s] = np.clip((9 - e) / 7, 0, 1) * ((low * 1.0) if CHIP_LOW_ONLY else (1 + 0.6 * low))
near[cb] = np.clip((8 - np.minimum(P[cb, 0] - PLO[cb, 0], PHI[cb, 0] - P[cb, 0])) / 6, 0, 1) * frontc
near[scr] = 0; chip = (chip_n > CHIP_BASE - 0.30 * np.clip(near, 0, 1.3)) & (near > 0.05) & (METAL == 0); METAL[chip] = 0.85; WEAR['chipTexels'] = int(chip.sum()); WEAR['metalEdgeTexels'] = int((METAL == 1).sum())
mlin = lin(np.array(LOOK['metal'][0])); BC = BC * (1 - METAL[:, None]) + mlin * METAL[:, None]; RO = RO * (1 - METAL) + LOOK['metal'][1] * METAL; ME = ME * (1 - METAL) + LOOK['metal'][2] * METAL
# occlusion: Cycles AO (32 samples, 120 cm) smoothed inside islands, 80 %, floor 0.35, joints on top
ao_img = np.load(os.path.join(WORK, 'ao.npy'))[::-1]; cf = cov.astype(np.float64); acc = np.where(cov, ao_img, 0.0); wsum = cf.copy()
for _ in range(2):
    a2 = acc.copy(); w2 = wsum.copy()
    for sy, sx in ((0, 1), (0, -1), (1, 0), (-1, 0)): a2 += np.roll(np.roll(acc, sy, 0), sx, 1) * np.roll(np.roll(cf, sy, 0), sx, 1) * cf; w2 += np.roll(np.roll(wsum, sy, 0), sx, 1) * np.roll(np.roll(cf, sy, 0), sx, 1) * cf
    acc, wsum = a2, w2
AO = np.clip(1 - 0.8 * (1 - np.where(cov, acc / np.maximum(wsum, 1e-9), 1.0)[ys, xs]), 0.35, 1) * AOF
# tangent-space normal, MikkTSpace convention, DirectX green
g = HG - (HG * N).sum(1, keepdims=True) * N; NP = N - g; NP /= np.linalg.norm(NP, axis=1, keepdims=True)
T = TU - (TU * N).sum(1, keepdims=True) * N; T /= np.linalg.norm(T, axis=1, keepdims=True); Bx = np.cross(N, T); sg = np.sign((Bx * TV).sum(1)); sg[sg == 0] = 1; Bv = Bx * sg[:, None]
TS = np.stack([(NP * T).sum(1), (NP * Bv).sum(1), (NP * N).sum(1)], 1)
def jfa(mask):
    near_ = np.where(mask[..., None], np.stack(np.nonzero(np.ones_like(mask)), -1).reshape(RES, RES, 2), -1).astype(np.int32); k = RES // 2; yy, xx = np.mgrid[0:RES, 0:RES]
    while k >= 1:
        best = near_.copy(); bd = np.where(best[..., 0] >= 0, (best[..., 0] - yy) ** 2 + (best[..., 1] - xx) ** 2, 1 << 40)
        for dy in (-k, 0, k):
            for dx in (-k, 0, k):
                if dy == 0 and dx == 0: continue
                cand = np.full_like(near_, -1); ys0, ye0 = max(0, -dy), RES - max(0, dy); xs0, xe0 = max(0, -dx), RES - max(0, dx); cand[ys0:ye0, xs0:xe0] = near_[ys0 + dy:ye0 + dy, xs0 + dx:xe0 + dx]
                cd = np.where(cand[..., 0] >= 0, (cand[..., 0] - yy) ** 2 + (cand[..., 1] - xx) ** 2, 1 << 40); b = cd < bd; best[b] = cand[b]; bd[b] = cd[b]
        near_ = best; k //= 2
    return near_
NEAR = jfa(cov)
def image(vals):
    im = np.zeros((RES, RES, vals.shape[1])); im[ys, xs] = vals; return im[NEAR[..., 0], NEAR[..., 1]]
bc8 = np.clip(np.round(srgb(np.clip(BC, 0, 1)) * 255), 0, 255); orm = np.stack([AO, np.clip(RO, 0.04, 1), np.clip(ME, 0, 1)], 1); nrm = np.stack([TS[:, 0] * .5 + .5, 1 - (TS[:, 1] * .5 + .5), TS[:, 2] * .5 + .5], 1)
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)
for fn, arr in (('T_C03_Interior_BC.png', image(bc8)), ('T_C03_Interior_N.png', np.round(image(nrm) * 255)), ('T_C03_Interior_ORM.png', np.round(image(orm) * 255))):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'textures', fn), optimize=True)
np.save(os.path.join(WORK, 'face_map.npy'), FACE)
roles = {r: int((ROLE == r).sum()) for r in LOOK}
json.dump({'tag': TAG, 'covered': n, 'coveredFraction': round(n / RES / RES, 4), 'overlapTexels': overlap, 'texelsByRole': roles, 'wear': WEAR, 'look': LOOK, 'deckJointsX': DECK_X, 'deckJointsY': DECK_Y, 'linerRings': RINGS_LINER,
           'coolingScreenTexelsKeptPlain': int(scr.sum()), 'groovedTexels': int((np.abs(HG).sum(1) > 0).sum()), 'aoMean': float(AO.mean())}, open(os.path.join(WORK, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P8_TEX', TAG, 'covered', n, 'overlap', overlap, WEAR, roles)

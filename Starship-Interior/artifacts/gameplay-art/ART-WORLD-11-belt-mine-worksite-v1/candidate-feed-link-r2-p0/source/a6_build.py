# MAIN659 R2 greybox (user chose R2 after the pre-model sketch): face-foot pickup hopper -> four enclosed conveyor galleries joined by three transfer
# towers -> discharge chute into the installed crusher top hopper (0, 126.5, 35). Built with the installed WORLD-04 kit (w04_kit.Piece span / beam), two
# slots as the installed mine equipment: 0 = MI_W04_GreyStructure (game: MI_W11_MineShell, yellow), 1 = MI_W04_GreyDark (game: MI_W11_MineFrame, dark).
# Pivot = site origin (0, 0, 0), as rows north-wall624 / bridge637. Support feet are found by a vertical ray onto the installed scene (floor, deck or crusher
# roof) and refused if they would land on the crew module, its link or the gantry. Writes parts.npz, tris_m.npy (+ part ids), layout.json.
# Usage: python a6_build.py <scene dir> <routes dir> <out dir>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; W04S = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'source'); sys.path.insert(0, W04S); import w04_kit as WK
SC, RT, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(RT, 'routes.json'), encoding='utf-8')); R2 = [r for r in R['routes'] if r['name'].startswith('R2')][0]; PTS = R2['points']
Z = np.load(os.path.join(SC, 'scene.npz'), allow_pickle=True); T = Z['tris']; NM = Z['names']; keep = NM != 'berth'; T, NM = T[keep], NM[keep]
SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark']; SH, DK = SLOTS; cm = lambda v: tuple(float(x) * 100.0 for x in v)
PARTS = {}
def part(n, what): p = WK.Piece(n, SLOTS, pivot=(0.0, 0.0, 0.0), what=what); PARTS[n] = p; return p
V0 = T[:, 0]; E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]
def down(x, y, z):
    o = np.array([x, y, z]); d = np.array([0, 0, -1.0]); pv = np.cross(d, E2); det = np.einsum('ij,ij->i', E1, pv); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - V0
    u = np.einsum('ij,ij->i', tv, pv) * inv; q = np.cross(tv, E1); w = (q @ d) * inv; t = np.einsum('ij,ij->i', E2, q) * inv; m = ok & (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9) & (t > 1e-4)
    if not m.any(): return None, None
    k = np.where(m)[0][np.argmin(t[m])]; return float(z - t[k]), str(NM[k])
BAD_FOOT = {'reuse00', 'reuse03', '000', 'reuse04', 'reuse05', '003', '001'}
GW, GH, CH = 3.2, 1.6, 0.4                    # gallery width, body height above the chord, chord depth; belt line = body top - 0.4
LAY = {'legs': [], 'towers': [], 'supports': []}
def gallery(name, a, b, k):
    """enclosed gallery from belt-line point a to b: yellow body (belt-1.6 .. belt+0.4) on two dark chords (belt-2.0 .. belt-1.6)."""
    p = part(name, 'conveyor gallery %d (enclosed belt, yellow body on dark chords)' % k); a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a); s = np.cross(u, [0, 0, 1.0]); s /= np.linalg.norm(s); up = np.cross(s, u)
    def bm(p0, p1, w, h, slot): p.beam(cm(p0), cm(p1), w * 100, h * 100, slot, up=tuple(up))
    off = lambda c, dz: c + up * dz
    bm(off(a, -0.6), off(b, -0.6), GW, 2.0, SH)                                                         # body: belt-1.6 .. belt+0.4
    for sg in (-1, 1): bm(off(a, -1.8) + s * sg * (GW / 2 - 0.2), off(b, -1.8) + s * sg * (GW / 2 - 0.2), 0.4, 0.4, DK)   # chords: belt-2.0 .. belt-1.6
    bm(off(a, 0.45), off(b, 0.45), GW + 0.2, 0.1, DK)                                                  # dark roof sheet line (reads the gallery top edge)
    return p, u, s, up
def supports(name, a, b, spacing, keepout_t=()):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm((b - a)[:2]); n = max(1, int(L // spacing)); p = part(name, 'trestles under ' + name.split('_')[0]); u = (b - a) / np.linalg.norm(b - a)
    s = np.cross(u, [0, 0, 1.0]); s /= np.linalg.norm(s); feet = []
    for k in range(1, n + 1):
        t = k / (n + 1)
        if any(lo <= t <= hi for lo, hi in keepout_t): continue
        c = a + (b - a) * t; under = c[2] - 2.0
        legs_ok = []
        for sg in (-1, 1):
            q = c + s * sg * (GW / 2 - 0.2); fz, fn = down(q[0], q[1], under - 0.05)
            legs_ok.append((q, fz, fn))
        near_silo = any(min(np.hypot(q[0] - sx_, q[1] - 112.0) for sx_ in (-21.0, 21.0)) < 7.6 for q, _, _ in legs_ok)
        if near_silo or any(fz is None or fn in BAD_FOOT or (fn == '002' and (fz < 28.5 or abs(q[0]) > 12.5)) for q, fz, fn in legs_ok): LAY['supports'].append({'at': c[:2].round(2).tolist(), 'skipped': [fn for _, _, fn in legs_ok]}); continue
        for q, fz, fn in legs_ok: p.span(cm((q[0] - 0.25, q[1] - 0.25, fz)), cm((q[0] + 0.25, q[1] + 0.25, under)), DK)
        q0, q1 = legs_ok[0][0], legs_ok[1][0]; p.beam(cm((q0[0], q0[1], under - 0.25)), cm((q1[0], q1[1], under - 0.25)), 40, 50, DK)
        LAY['supports'].append({'at': c[:2].round(2).tolist(), 'underZ': round(under, 2), 'feet': [{'z': round(fz, 2), 'on': fn} for _, fz, fn in legs_ok]}); feet.append(c)
    if not p.V: del PARTS[name]
    return feet
def tower(name, x, y, z_in, z_out):
    top = max(z_in, z_out) + 2.0; fz, fn = down(x, y, top + 5.0) if False else down(x, y, min(z_in, z_out) - 2.5); p = part(name, 'transfer tower at (%.1f, %.1f): four dark columns, landings, yellow head house' % (x, y))
    for sx in (-1, 1):
        for sy in (-1, 1): p.span(cm((x + sx * 2.7 - 0.3, y + sy * 2.7 - 0.3, fz)), cm((x + sx * 2.7 + 0.3, y + sy * 2.7 + 0.3, top - 3.5)), DK)
    zz = fz + 6.0
    while zz < top - 6.0: p.span(cm((x - 3.0, y - 3.0, zz)), cm((x + 3.0, y + 3.0, zz + 0.3)), DK); zz += 8.0
    p.span(cm((x - 3.0, y - 3.0, top - 3.5)), cm((x + 3.0, y + 3.0, top)), SH)                                  # head house
    if z_out - z_in > 1.0: p.span(cm((x - 1.2, y - 1.2, fz)), cm((x + 1.2, y + 1.2, top - 3.5)), SH)           # elevator casing (the lift reads as one yellow shaft)
    LAY['towers'].append({'name': name, 'at': [x, y], 'footZ': round(fz, 2), 'footOn': fn, 'topZ': round(top, 2), 'heightM': round(top - fz, 2), 'beltIn': round(z_in, 2), 'beltOut': round(z_out, 2)})
# ---------------------------------------------------------------- pickup hopper at the face foot (the bench lip drops onto it)
(px, py, pz, _), (t0x, t0y, t0zi, t0zo), (t1x, t1y, t1zi, t1zo), (t2x, t2y, t2zi, t2zo), (hx, hy, hz, _) = PTS
pf, pfn = down(px, py, 10.0)
p = part('Pickup', 'receiving hopper at the face foot under the bench lip: yellow bin on four dark legs, feeding the first gallery')
for sx in (-1, 1):
    for sy in (-1, 1):
        lx, ly = px + sx * 3.2, py + 1.5 + sy * 3.2; lf, _ = down(lx, ly, pz + 1.4); p.span(cm((lx - 0.25, ly - 0.25, lf)), cm((lx + 0.25, ly + 0.25, pz + 1.5)), DK)
p.span(cm((px - 3.6, py + 1.5 - 3.6, pz + 1.5)), cm((px + 3.6, py + 1.5 + 3.6, pz + 4.5)), SH)
p.beam(cm((px, py + 1.5, pz + 1.5)), cm((px, py + 0.3, pz + 0.3)), 180, 180, SH)                        # throat onto the belt
# ---------------------------------------------------------------- galleries, towers, supports
A0 = np.array([px, py, pz]); A1 = np.array([t0x, t0y, t0zi]); B1 = np.array([t0x, t0y, t0zo]); A2 = np.array([t1x, t1y, t1zi]); B2 = np.array([t1x, t1y, t1zo]); A3 = np.array([t2x, t2y, t2zi]); B3 = np.array([t2x, t2y, t2zo])
HEAD = np.array([hx, hy, hz])
def trim(a, b, d0, d1): u = (b - a) / np.linalg.norm(b - a); return a + u * d0, b - u * d1
legs = [(A0, A1, 'Gallery1', ((0.0, 0.08),)), (B1, A2, 'Gallery2', ()), (B2, A3, 'Gallery3', ((0.18, 0.6),)), (B3, HEAD, 'Gallery4', ())]
for k, (a, b, nm, ko) in enumerate(legs):
    a2, b2 = trim(a, b, 0.0 if k == 0 else 3.0, 3.0 if k < 3 else -1.5)
    gallery(nm, a2, b2, k + 1); supports(nm + '_Supports', a2, b2, 13.0, ko)
    LAY['legs'].append({'name': nm, 'from': a.round(2).tolist(), 'to': b.round(2).tolist(), 'planM': round(float(np.linalg.norm((b - a)[:2])), 2), 'slopeDeg': round(math.degrees(math.atan2(b[2] - a[2], np.linalg.norm((b - a)[:2]))), 2)})
tower('Tower0', t0x, t0y, t0zi, t0zo); tower('Tower1', t1x, t1y, t1zi, t1zo); tower('Tower2', t2x, t2y, t2zi, t2zo)
# head: discharge hood + chute into the hopper (stops 0.6 m above the hopper rim, z 35)
p = part('Discharge', 'head end over the crusher top hopper: yellow hood and a dark chute dropping into the hopper (stops above the rim)')
p.span(cm((hx - 2.2, hy - 2.2, hz - 1.0)), cm((hx + 2.2, hy + 2.2, hz + 1.2)), SH); p.span(cm((hx - 1.0, hy - 1.0, 35.6)), cm((hx + 1.0, hy + 1.0, hz - 1.0)), DK)
u4 = (HEAD - B3) / np.linalg.norm(HEAD - B3); s4 = np.cross(u4, [0, 0, 1.0]); s4 /= np.linalg.norm(s4); HEADPOSTS = []
for sg in (-1, 1):
    q = HEAD - u4 * 3.5 + s4 * sg * (GW / 2 - 0.2); fz, fn = down(q[0], q[1], q[2] - 2.05); HEADPOSTS.append({'at': q[:2].round(2).tolist(), 'footZ': round(fz, 2), 'on': fn})
    assert fn == '002' and fz >= 34.5, (fz, fn)
    p.span(cm((q[0] - 0.25, q[1] - 0.25, fz)), cm((q[0] + 0.25, q[1] + 0.25, q[2] - 2.0)), DK)
hf, hfn = down(hx, hy, 35.5)
arr = {}
for n, pc in PARTS.items(): V, F, S = pc.arrays(); arr[n + '__V'] = V; arr[n + '__F'] = F; arr[n + '__S'] = S
np.savez_compressed(os.path.join(OUT, 'parts.npz'), **arr)
TT, ID, SS = [], [], []
for n, pc in PARTS.items(): t = pc.tris_ue() / 100.0; TT.append(t); ID += [n] * len(t); SS.append(pc.arrays()[2])
TT = np.concatenate(TT); np.save(os.path.join(OUT, 'tris_m.npy'), TT); np.save(os.path.join(OUT, 'tri_part.npy'), np.array(ID)); np.save(os.path.join(OUT, 'tri_slot.npy'), np.concatenate(SS))
LAY.update({'what': 'MAIN659 R2 feed link greybox (face foot -> crusher top hopper), appearance only, operations unchanged', 'pivot': 'site origin (0, 0, 0) m; assembly location (0, 0, 0), no rotation, as rows north-wall624 / bridge637',
            'slots': {'0': 'MI_W04_GreyStructure (game MI_W11_MineShell)', '1': 'MI_W04_GreyDark (game MI_W11_MineFrame)'}, 'triangles': int(len(TT)), 'trianglesBySlot': {s: int((np.concatenate(SS) == i).sum()) for i, s in enumerate(SLOTS)},
            'parts': {n: {'what': pc.what, 'triangles': int(len(pc.arrays()[1]))} for n, pc in PARTS.items()}, 'pickup': {'at': [px, py], 'floorZ': round(pf, 2), 'floorOn': pfn, 'beltZ': round(pz, 2)},
            'head': {'at': [hx, hy], 'beltZ': hz, 'hopperRimZ': 35.0, 'chuteBottomZ': 35.6, 'below': [round(hf, 2) if hf is not None else None, hfn], 'headPosts': HEADPOSTS}, 'gallery': {'widthM': GW, 'bodyBelowBeltM': 1.6, 'chordBelowBeltM': 2.0, 'roofAboveBeltM': 0.5}})
json.dump(LAY, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({k: LAY[k] for k in ('triangles', 'trianglesBySlot', 'towers', 'pickup', 'head')}, ensure_ascii=False)); print('supports', [(s['at'], s.get('skipped') or [f['on'] for f in s['feet']]) for s in LAY['supports']])

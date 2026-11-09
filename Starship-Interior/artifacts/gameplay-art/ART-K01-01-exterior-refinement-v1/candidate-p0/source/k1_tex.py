# ART-K01-01 (Claude, MAIN406): compose the shared texture set from the build's atlas data (numpy, no Blender).
# Every candidate triangle is rasterised into the 2048 atlas (UV0) with its part, role (part + source slot), panel id, edge kind (1 bevel chamfer,
# 2 widened strip, 3 plate seam, 4 rail insert), face normal and interpolated world position (UE cm). Three material classes, per texel:
#   paint  - role albedo (the in-game linear tint) x small panel offset x low-frequency 3D noise; satin hull coat, matte heat coat on the shoulders
#   metal  - structural bands, rub rails, keel: dark steel with a metallic response; bare steel only where a contact edge is worn (rails, keel
#            underside, service-cover rim), patchy along the edge
#   seal   - dark matte gasket in the plate seams and the rail insert, on the service-cover sides, and as a band along real junctions measured in
#            3D (shoulder / hull, cover / shoulder, rail / hull) with a voxel distance field
# Writes textures/T_K01Ext_BC.png (sRGB), textures/T_K01Ext_ORM.png (linear: R AO, G roughness, B metallic), swatches for the backup parts in
# the top band, data/candidate.json and data/materials.json.
# Usage: python k1_tex.py <游戏 root> <source dir> <candidate work dir> <look json>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
G, SRC, CAND, LOOKP = sys.argv[1:5]
LOOK = json.load(open(LOOKP, encoding='utf-8')); PR = json.load(open(os.path.join(SRC, 'k1_params.json'), encoding='utf-8'))
IDX = json.load(open(os.path.join(G, 'Starship-Unreal-Lab/Automation/Evidence/Exterior406/source-index.json'), encoding='utf-8'))
SLOTS = {p['id']: p['slotNames'] for p in IDX['parts']}
S = PR['atlas']['size']; Z = np.load(os.path.join(CAND, 'data', 'atlas.npz'))
IDS = sorted({k.split('__')[0] for k in Z.files}); PIDX = {p: k for k, p in enumerate(IDS)}
D = {pid: {k: Z['%s__%s' % (pid, k)] for k in ('uv', 'pos', 'n', 'slot', 'panel', 'chamfer')} for pid in IDS}


def vnoise(P, seed):
    i = np.floor(P).astype(np.int64); f = P - i; f = f * f * f * (f * (f * 6 - 15) + 10)
    def h(a, b, c):
        x = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (seed * 2654435761)
        x = (x ^ (x >> 13)) * 1274126177; x = x ^ (x >> 16); return ((x & 0xFFFF).astype(np.float64) / 65535.0) * 2 - 1
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out


def u01(key): return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF * 2 - 1


# ---------------------------------------------------------------- rasterise
ROLE = np.full((S, S), -1, np.int16); PART = np.full((S, S), -1, np.int8); POS = np.zeros((S, S, 3), np.float32); NRM = np.zeros((S, S, 3), np.float32)
PAN = np.zeros((S, S, 2), np.float32); EDGE = np.zeros((S, S), np.int8)
roles = sorted({r for d in LOOK['roles'].values() for r in d.values()}); RID = {r: k for k, r in enumerate(roles)}
stats = {}
for pid in IDS:
    d = D[pid]; uv, pos = d['uv'], d['pos']; px = uv[..., 0] * S - 0.5; py = (1.0 - uv[..., 1]) * S - 0.5; n = 0
    for t in range(len(uv)):
        r = RID[LOOK['roles'][pid][SLOTS[pid][d['slot'][t]]]]; po = (u01('%s/%d/a' % (pid, d['panel'][t])), u01('%s/%d/b' % (pid, d['panel'][t])))
        x0, x1 = max(int(np.floor(px[t].min())), 0), min(int(np.ceil(px[t].max())), S - 1); y0, y1 = max(int(np.floor(py[t].min())), 0), min(int(np.ceil(py[t].max())), S - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); X = X.ravel(); Y = Y.ravel()
        (ax, ay), (bx, by), (cx, cy) = zip(px[t], py[t]); dd = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(dd) < 1e-12: continue
        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / dd; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / dd; l3 = 1 - l1 - l2
        m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not m.any(): continue
        X, Y, l1, l2, l3 = X[m], Y[m], l1[m], l2[m], l3[m]
        ROLE[Y, X] = r; PART[Y, X] = PIDX[pid]; EDGE[Y, X] = d['chamfer'][t]; PAN[Y, X] = po; NRM[Y, X] = d['n'][t]
        POS[Y, X] = l1[:, None] * pos[t, 0] + l2[:, None] * pos[t, 1] + l3[:, None] * pos[t, 2]; n += int(m.sum())
    stats[pid] = n
filled = ROLE >= 0


# ---------------------------------------------------------------- junction seal bands: texels of A within dist of B's surface (voxel field)
def surface_samples(pid, step, lo=None, hi=None):
    T = D[pid]['pos'].astype(np.float64)
    if lo is not None: T = T[np.all((T.max(1) >= lo) & (T.min(1) <= hi), axis=1)]                # only triangles overlapping the query box
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; k = np.maximum(1, np.ceil(area / (step * step) * 2)).astype(int)
    rng = np.random.default_rng(406); tid = np.repeat(np.arange(len(T)), k); r1 = np.sqrt(rng.random(len(tid))); r2 = rng.random(len(tid))
    return a[tid] * (1 - r1)[:, None] + b[tid] * (r1 * (1 - r2))[:, None] + c[tid] * (r1 * r2)[:, None]


def surface_dist(qmask, target, maxd, step=1.0, points=None):
    """distance (cm) from the texels in qmask to the target part's surface (or to given points), from dense samples bucketed in a hash grid"""
    Qall = POS[qmask].astype(np.float64); out_all = np.full(len(Qall), np.inf)
    TT = D[target]['pos'].reshape(-1, 3) if points is None else points
    if not len(TT): return out_all
    tlo = TT.min(0) - maxd - 1.0; thi = TT.max(0) + maxd + 1.0
    near = np.all((Qall >= tlo) & (Qall <= thi), axis=1); Q = Qall[near]; out = np.full(len(Q), np.inf)   # only texels inside the target's box
    if not len(Q): return out_all
    lo = Q.min(0) - maxd - 1.0; hi = Q.max(0) + maxd + 1.0
    P = surface_samples(target, step, lo, hi) if points is None else points[np.all((points >= lo) & (points <= hi), axis=1)]
    if not len(P): return out_all
    cell = maxd + 1.0; M = np.array([1, 1 << 20, 1 << 40], np.int64)
    kp = np.floor((P - lo) / cell).astype(np.int64) + 1; keyp = (kp * M).sum(1); op = np.argsort(keyp); keyp = keyp[op]; P = P[op]
    kq = np.floor((Q - lo) / cell).astype(np.int64) + 1; keyq = (kq * M).sum(1); oq = np.argsort(keyq); ks = keyq[oq]
    uk, start = np.unique(ks, return_index=True); end = np.r_[start[1:], len(ks)]
    offs = (np.array([[a, b, c] for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)], np.int64) * M).sum(1)
    for key, s0, s1 in zip(uk, start, end):
        lo_i = np.searchsorted(keyp, key + offs, 'left'); hi_i = np.searchsorted(keyp, key + offs, 'right')
        idx = np.concatenate([np.arange(a, b) for a, b in zip(lo_i, hi_i) if b > a]) if (hi_i > lo_i).any() else None
        if idx is None: continue
        qi = oq[s0:s1]; dd = np.sqrt(((Q[qi, None, :] - P[None, idx, :]) ** 2).sum(-1)).min(1); out[qi] = dd
    out_all[near] = out; return out_all


SEALW = np.zeros((S, S), np.float32); seal_log = {}                                  # soft seal weight (1.2 cm ramp, no staircase)
for rule in LOOK['sealBands']:
    q = filled & np.isin(PART, [PIDX[p] for p in rule['on'] if p in PIDX])
    for tgt in rule['near']:
        if tgt not in PIDX: continue
        d = surface_dist(q, tgt, rule['distCm'] + 1.0); wgt = np.clip((rule['distCm'] + 0.6 - d) / 1.2, 0.0, 1.0)
        cur = SEALW[q]; SEALW[q] = np.maximum(cur, wgt); seal_log['%s<-%s' % ('+'.join(rule['on']), tgt)] = int((wgt > 0.5).sum())
SEALW[filled & np.isin(EDGE, (3, 4))] = 1.0                                          # plate seams and the rail insert
# continuous seam line on every real plate boundary (paint / structure / module / shoulder coat / frame), also where no groove could be cut
SC_ROLES = set(LOOK['seamLine']['roles']); hw = LOOK['seamLine']['halfWidthCm']; seam_log = {}
for pid in IDS:
    d = D[pid]; rl = [LOOK['roles'][pid][SLOTS[pid][s]] for s in d['slot']]; E = {}
    for t, tri in enumerate(np.round(d['pos'], 2)):
        for k in range(3):
            a, b = tuple(tri[k]), tuple(tri[(k + 1) % 3]); E.setdefault((min(a, b), max(a, b)), set()).add(rl[t])
    segs = [np.array(k) for k, r in E.items() if len(r) > 1 and r <= SC_ROLES]
    if not segs: continue
    pts = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 0.5) + 1))[:, None] for a, b in segs])
    q = filled & (PART == PIDX[pid]); dd = surface_dist(q, pid, hw + 1.0, points=pts); wgt = np.clip((hw + 0.4 - dd) / 0.8, 0.0, 1.0)
    SEALW[q] = np.maximum(SEALW[q], wgt); seam_log[pid] = {'segments': len(segs), 'texels': int((wgt > 0.5).sum())}
seal_log['seamLine'] = seam_log
RIM = np.zeros((S, S), bool)                                                          # finished steel edge trim on the service covers
for pid in LOOK.get('rimTrim', []):
    if pid in PIDX: RIM |= filled & (PART == PIDX[pid]) & (EDGE == 1)
for pid in LOOK.get('sideSeal', []):                                                  # service-cover sides (slanted faces across the plate)
    if pid not in PIDX: continue
    T = D[pid]['pos']; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); pn = D[pid]['n'][np.argmax(ar)]
    q = filled & (PART == PIDX[pid]); side = (np.abs(NRM[q] @ pn) < 0.6) & (EDGE[q] == 0); cur = SEALW[q]; SEALW[q] = np.where(side, 1.0, cur); seal_log['side ' + pid] = int(side.sum())


# ---------------------------------------------------------------- materials
Pw = POS[filled].astype(np.float64); rr = ROLE[filled]; pa = PAN[filled]; ed = EDGE[filled]; sw_ = SEALW[filled].astype(np.float64)
alb = np.zeros((len(rr), 3)); rough = np.zeros(len(rr)); metal = np.zeros(len(rr))
nb1 = vnoise(Pw / LOOK['broadScaleCm'], 11); nb2 = vnoise(Pw / LOOK['broadScaleCm'] * 1.31 + 7.3, 23); nw = vnoise(Pw / LOOK['wear']['alongCm'], 53)
W = LOOK['wear']; wear = np.zeros(len(rr))
for role, k in RID.items():
    q = rr == k; L = LOOK['look'][role]
    tone = (1 + L['panelTone'] * pa[q, 0]) * (1 + L['broadTone'] * nb1[q])
    alb[q] = np.array(L['albedo']) * tone[:, None]
    rough[q] = L['rough'] + L['panelRough'] * pa[q, 1] + L['broadRough'] * nb2[q]
    metal[q] = L['metal']
    if L.get('wear'):
        e = np.isin(ed[q], (1, 2))
        if 'wearBelowCm' in L: e &= Pw[q, 2] < L['wearBelowCm']
        cov = L['wear']; s = W['softness']; m = np.clip((nw[q] * 0.5 + 0.5 - (1 - cov) + s) / (2 * s), 0, 1); wear[q] = np.where(e, m, 0.0)
alb = alb * (1 - wear[:, None]) + np.array(W['albedo']) * wear[:, None]; rough = rough * (1 - wear) + W['rough'] * wear; metal = metal * (1 - wear) + W['metal'] * wear
rim = RIM[filled]; RT = LOOK['rim']; alb[rim] = RT['albedo']; rough[rim] = RT['rough']; metal[rim] = RT['metal']
SL = LOOK['seal']; alb = alb * (1 - sw_[:, None]) + np.array(SL['albedo']) * sw_[:, None]; rough = rough * (1 - sw_) + SL['rough'] * sw_; metal = metal * (1 - sw_) + SL['metal'] * sw_
rough = np.clip(rough, 0.05, 1.0); metal = np.clip(metal, 0.0, 1.0); alb = np.clip(alb, 0.0, 1.0)
def srgb(x): return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
BC = np.zeros((S, S, 3), np.float32); ORM = np.zeros((S, S, 3), np.float32)
BC[filled] = srgb(alb); ORM[filled, 1] = rough; ORM[filled, 2] = metal
ao = np.asarray(Image.open(os.path.join(CAND, 'textures', 'ao_bake.png')).convert('L'), np.float32) / 255.0
ORM[..., 0] = np.where(filled, ao, 1.0)
band = int(round(PR['atlas']['swatchBand'] * S)); sw = {}
for name, (cx, cy) in LOOK['swatches'].items():                               # flat swatches for the backup parts (top band, no variation)
    x0, y0 = 8 + cx * 128, 6 + cy * 56; x1, y1 = x0 + 112, min(y0 + 44, band - 6)
    L = W if name == 'wear' else SL if name == 'seal' else LOOK['look'][name]
    BC[y0:y1, x0:x1] = srgb(np.array(L['albedo'])); ORM[y0:y1, x0:x1] = (1.0, L['rough'], L['metal']); filled[y0:y1, x0:x1] = True
    sw[name] = {'pixelRect': [x0, y0, x1, y1], 'uvCentre': [(x0 + x1) / 2 / S, 1 - (y0 + y1) / 2 / S], 'uvHalf': [(x1 - x0) / 2 / S * 0.8, (y1 - y0) / 2 / S * 0.8]}
known = filled.copy()                                                           # dilate islands so mips never sample empty texels
for _ in range(LOOK['dilatePx']):
    acc_b = np.zeros_like(BC); acc_o = np.zeros_like(ORM); cnt = np.zeros((S, S), np.float32)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        k = np.roll(np.roll(known, dy, 0), dx, 1); acc_b += np.roll(np.roll(BC, dy, 0), dx, 1) * k[..., None]; acc_o += np.roll(np.roll(ORM, dy, 0), dx, 1) * k[..., None]; cnt += k
    new = (~known) & (cnt > 0); BC[new] = acc_b[new] / cnt[new, None]; ORM[new] = acc_o[new] / cnt[new, None]; known |= new
for k in range(3): ORM[~known, k] = (1.0, 0.5, 0.0)[k]
os.makedirs(os.path.join(CAND, 'textures'), exist_ok=True)
Image.fromarray((np.clip(BC, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(CAND, 'textures', 'T_K01Ext_BC.png'))
Image.fromarray((np.clip(ORM, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(CAND, 'textures', 'T_K01Ext_ORM.png'))
classes = {'seal': int((sw_ > 0.5).sum()), 'wornMetal': int((wear > 0.5).sum())}
cand = {'attempt': LOOK['attempt'], 'parts': {pid: {'fbx': 'fbx/%s.fbx' % pid, 'slotMaterials': {s: 'K01Ext' for s in SLOTS[pid]}} for pid in IDS},
        'textures': {'bc': 'textures/T_K01Ext_BC.png', 'orm': 'textures/T_K01Ext_ORM.png'}, 'materials': {'K01Ext': {}}, 'swatches': sw}
json.dump(cand, open(os.path.join(CAND, 'data', 'candidate.json'), 'w', encoding='utf-8'), indent=1)
spec = {'id': 'ART-K01-01 private exterior material (candidate)',
        'parent': {'name': 'M_K01Exterior (new; used only by the MAIN406 parts)', 'blendMode': 'Opaque', 'shadingModel': 'DefaultLit', 'twoSided': False,
                   'inputs': {'BaseColor': 'T_K01Ext_BC.rgb, sRGB, TexCoord[0]', 'Roughness': 'T_K01Ext_ORM.g, linear, TexCoord[0]', 'Metallic': 'T_K01Ext_ORM.b, linear, TexCoord[0]',
                              'AmbientOcclusion': 'T_K01Ext_ORM.r, linear, TexCoord[0]', 'Normal': 'none (the edge work is geometry)', 'Specular': 'default 0.5'}},
        'instances': {'MI_K01Ext': {'parent': 'M_K01Exterior', 'parameters': {}}},
        'binding': {pid: {s: 'MI_K01Ext' for s in SLOTS[pid]} for pid in IDS},
        'textures': {'T_K01Ext_BC': {'file': 'textures/T_K01Ext_BC.png', 'size': S, 'sRGB': True, 'compression': 'Default', 'mips': 'FromTextureGroup'},
                     'T_K01Ext_ORM': {'file': 'textures/T_K01Ext_ORM.png', 'size': S, 'sRGB': False, 'compression': 'Masks', 'mips': 'FromTextureGroup', 'channels': 'R AO, G roughness, B metallic'}},
        'uv': {'UV0 UVMap': 'shared atlas (replaces the per-face 0..1 tile, which no shipped material reads for Family 0)', 'UV1 SourceProjection': 'kept (carried through the edge work by interpolation)'},
        'sharedMaterialsUntouched': ['MI_mat_0237', 'MI_mat_0239', 'MI_mat_0241'], 'classes': {'paint': 'paint, module, shoulderPaint', 'metal': 'structure, shoulderStructure, rail, keel, hatch + worn edges', 'seal': LOOK['seal']},
        'sealBands': LOOK['sealBands'], 'roles': LOOK['roles'], 'look': LOOK['look'], 'wear': LOOK['wear'], 'swatches': sw}
json.dump(spec, open(os.path.join(CAND, 'data', 'materials.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K1_TEX filled', int(filled.sum()), 'coverage %.3f' % filled.mean(), 'classes', classes, 'seal bands', seal_log, 'per part', stats)

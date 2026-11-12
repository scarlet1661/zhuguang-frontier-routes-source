# ART-WORLD-06 industrial port (Claude, MAIN495 item 1): one 2048 set (BaseColor sRGB, DirectX normal, ORM) for the six private hub variants.
# Every texel is rasterised from the new UV0 onto the piece as drawn (piece-local UE cm) and coloured from its 3D position, so seams agree and
# nothing tiles. Read at approach / berth distance (texel ~8-10 cm on visible faces):
#   structure slot - large cladding plates (vertical 400 x 250 cm, brick rows; roofs 500 x 500), 16 cm recessed seams, structural bands every
#                    600 cm of height and 40 cm corner trim (raised, darker), a soft base grime band, ~5 % replaced plates (cleaner shade);
#                    per-module industrial paint (terminal / tower / spine warm grey, cargo bays ochre-orange, supply arm crane yellow);
#                    function marks only where they mean something: 60 cm hazard chevrons at the terminal's pad-facing base, the supply-arm tip
#                    ends, and the cargo-bay door sill; an ochre identity band near the top of the terminal and the tower; a cargo door panel
#                    on each bay's pad-facing side;
#   dark slot      - dark structural steel with raised ribs every 160 cm (solar boom: rings every 150 cm);
#   glass slot     - not textured (keeps the shared MI_W04_GreyGlass); flat filler only.
# No text, no emission, no fine line grids, no random chipping. Usage: python i6_tex.py <work dir> <attempt tag>
import sys, os, json, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import i6_common as C
WORK, TAG = sys.argv[1], sys.argv[2]; RES = 2048
DESIGN = {'attempt-1': {'paint': {'SM_W04_Hub_Terminal': (0.50, 0.49, 0.45), 'SM_W04_Hub_Tower': (0.52, 0.50, 0.46), 'SM_W04_Hub_Spine': (0.47, 0.45, 0.40),
                                  'SM_W04_Hub_CargoBay': (0.66, 0.45, 0.17), 'SM_W04_Hub_SupplyArm': (0.72, 0.57, 0.16), 'SM_W04_Hub_SolarBoom': (0.50, 0.49, 0.45)},
                        'trim': (0.25, 0.25, 0.24), 'dark': (0.16, 0.165, 0.17), 'rib': (0.25, 0.255, 0.26), 'hazY': (0.80, 0.62, 0.12), 'hazK': (0.07, 0.07, 0.07),
                        'ochre': (0.70, 0.50, 0.15), 'door': (0.30, 0.30, 0.29), 'seamMul': 0.74, 'grime': 0.14, 'patch': 0.05, 'normalDepthCm': 1.5}}[TAG]
D = DESIGN; lin = lambda c: np.where(np.asarray(c, float) <= 0.04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + 0.055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
M = [C.load(n) for n in C.PIECES]
for m in M:
    m['uv'] = np.load(os.path.join(WORK, 'uv0_%s.npy' % m['name'])); m['grp'] = np.load(os.path.join(WORK, 'group_%s.npy' % m['name'])); m['vis'] = np.load(os.path.join(WORK, 'vis_%s.npy' % m['name'])) > 0
    m['slotName'] = [C.SLOTS[m['name']][s] for s in m['slot']]; NF = m['NC'].reshape(-1, 3, 3).mean(1)[:, [1, 0, 2]]; m['NF'] = NF / np.linalg.norm(NF, axis=1, keepdims=True)
    P3 = m['UE'][m['corner']].reshape(-1, 3, 3); m['P3'] = P3; m['lo'], m['hi'] = m['UE'].min(0), m['UE'].max(0)
    # 2D frame per face: vertical faces (s along the face, t = z); horizontal faces (s = x, t = y); bounds per coplanar group
    S2 = np.zeros((len(P3), 3, 2)); m['vert'] = np.abs(m['NF'][:, 2]) < 0.7; m['H'] = np.zeros((len(P3), 3))
    for f in range(len(P3)):
        if m['vert'][f]: h = np.cross([0, 0, 1.0], m['NF'][f]); h /= np.linalg.norm(h); m['H'][f] = h; S2[f] = np.c_[P3[f] @ h, P3[f][:, 2]]
        else: S2[f] = P3[f][:, :2]
    m['gb'] = {g: (S2[m['grp'] == g].reshape(-1, 2).min(0), S2[m['grp'] == g].reshape(-1, 2).max(0)) for g in set(m['grp'].tolist())}
    a3 = np.linalg.norm(np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]), axis=1) / 2; U = m['uv'].reshape(-1, 3, 2); a2 = np.abs(np.cross(U[:, 1] - U[:, 0], U[:, 2] - U[:, 0])) / 2 * RES * RES
    m['cmPerTexel'] = np.sqrt(a3 / np.maximum(a2, 1e-12))
# ---------------------------------------------------------------- rasterise UV0 -> (piece, face, barycentric)
FACE = np.full((RES, RES), -1, np.int32); MESH = np.full((RES, RES), -1, np.int8); BAR = np.zeros((RES, RES, 3), np.float32); MINB = np.zeros((RES, RES), np.float32); overlap = 0
for mi, m in enumerate(M):
    for f in range(len(m['P3'])):
        uv = m['uv'][3 * f:3 * f + 3]; px = uv[:, 0] * RES; py = (1 - uv[:, 1]) * RES
        x0, x1 = int(max(0, math.floor(px.min() - .5))), int(min(RES - 1, math.ceil(px.max() + .5))); y0, y1 = int(max(0, math.floor(py.min() - .5))), int(min(RES - 1, math.ceil(py.max() + .5)))
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
        if abs(d) < 1e-12: continue
        l0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / d; l1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / d; l2 = 1 - l0 - l1
        mb = np.minimum(np.minimum(l0, l1), l2); ins = mb >= -1e-9
        if not ins.any(): continue
        sub = (slice(y0, y1 + 1), slice(x0, x1 + 1)); F_ = FACE[sub]; Mm = MESH[sub]; taken = F_ >= 0
        overlap += int((taken & ((F_ != f) | (Mm != mi)) & (MINB[sub] > 1e-3) & (mb > 1e-3)).sum())
        w = ins & (~taken | (mb > MINB[sub])); F_[w] = f; Mm[w] = mi; MINB[sub][w] = mb[w]; B = BAR[sub]; B[w, 0] = l0[w]; B[w, 1] = l1[w]; B[w, 2] = l2[w]
cov = FACE >= 0; ys, xs = np.nonzero(cov); n = len(ys); MID = MESH[ys, xs].astype(int); FID = FACE[ys, xs].astype(int)
P = np.zeros((n, 3)); NRM = np.zeros((n, 3)); SN = np.empty(n, object); PIECE = np.empty(n, object); VERT = np.zeros(n, bool); S = np.zeros(n); Tt = np.zeros(n); GLO = np.zeros((n, 2)); GHI = np.zeros((n, 2)); VISF = np.zeros(n, bool); CMT = np.zeros(n)
for mi, m in enumerate(M):
    sel = np.nonzero(MID == mi)[0]
    if not len(sel): continue
    f = FID[sel]; bar = BAR[ys[sel], xs[sel]].astype(float); Q = (m['P3'][f] * bar[..., None]).sum(1); P[sel] = Q; NRM[sel] = m['NF'][f]; SN[sel] = np.array(m['slotName'], object)[f]; PIECE[sel] = m['name']; VERT[sel] = m['vert'][f]
    S[sel] = np.where(m['vert'][f], (Q * m['H'][f]).sum(1), Q[:, 0]); Tt[sel] = np.where(m['vert'][f], Q[:, 2], Q[:, 1]); g = m['grp'][f]; GLO[sel] = np.array([m['gb'][k][0] for k in g]); GHI[sel] = np.array([m['gb'][k][1] for k in g]); VISF[sel] = m['vis'][f]; CMT[sel] = m['cmPerTexel'][f]
def _h(*ii, seed=0):
    hh = np.int64(seed) * 2654435761
    for k, i in enumerate(ii): hh = hh ^ (i.astype(np.int64) * (73856093, 19349663, 83492791)[k % 3])
    hh = hh & 0xFFFFFFFF; hh = ((hh ^ (hh >> 13)) * 1274126177) & 0xFFFFFFFF; hh = hh ^ (hh >> 16); return (hh & 0xFFFFFF) / float(0x1000000)
sstep = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
BC = np.zeros((n, 3)); RO = np.full(n, 0.6); AO = np.ones(n); HGT = np.zeros(n); ROLE = np.full(n, 'plate', object)
pid = np.array([C.PIECES.index(p) for p in PIECE]); paint = lin(np.array([D['paint'][p] for p in PIECE]))
struct = SN == 'MI_W04_GreyStructure'; dark = SN == 'MI_W04_GreyDark'; glass = SN == 'MI_W04_GreyGlass'
ds, dt_ = S - GLO[:, 0], Tt - GLO[:, 1]; us, ut = GHI[:, 0] - S, GHI[:, 1] - Tt; W_ = GHI[:, 0] - GLO[:, 0]; Hh = GHI[:, 1] - GLO[:, 1]
# ---- structure plates
pw = np.where(VERT, 400.0, 500.0); ph = np.where(VERT, 250.0, 500.0); row = np.floor(Tt / ph); off = np.where(VERT & (row % 2 == 1), pw / 2, 0.0); col = np.floor((S + off) / pw)
fs = (S + off) - col * pw; ft = Tt - row * ph; seam = np.minimum(np.minimum(fs, pw - fs), np.minimum(ft, ph - ft)) < 8.0
pv = 1 + 0.06 * (_h(col, row, pid, seed=3) - 0.5); patch = _h(col, row, pid, seed=11) < D['patch']
b = struct.copy(); BC[b] = paint[b] * pv[b, None]; BC[b & patch] *= 1.07; RO[b] = np.where(patch[b], 0.52, 0.58)
s_ = b & seam; BC[s_] *= D['seamMul']; RO[s_] = 0.7; AO[s_] = 0.8; HGT[s_] = -1.0; ROLE[s_] = 'seam'
band = b & VERT & ((Tt % 600.0) < 45.0) & (dt_ > 60) & (ut > 60); BC[band] = lin(D['trim']); RO[band] = 0.5; HGT[band] = 0.8; AO[band] = 1.0; ROLE[band] = 'band'
edge = b & ((np.minimum(ds, us) < 40.0) & (W_ > 200)); BC[edge] = lin(D['trim']) * 1.05; RO[edge] = 0.5; HGT[edge] = 0.6; AO[edge] = 1.0; ROLE[edge] = 'trim'
gr = b & VERT; k = gr & (dt_ < 150); BC[k] *= (1 - D['grime'] * (1 - sstep(0, 150, dt_[k])))[:, None]; AO[k] *= (1 - 0.1 * (1 - sstep(0, 150, dt_[k])))
# ochre identity band near the top of the terminal and the tower (vertical structure faces, 200-300 cm below the top of the face)
oc = b & VERT & np.isin(PIECE, ['SM_W04_Hub_Terminal', 'SM_W04_Hub_Tower']) & (ut > 200) & (ut < 300) & (Hh > 600); BC[oc] = lin(D['ochre']); RO[oc] = 0.55; ROLE[oc] = 'identity'
def chevron(mask):
    ky = ((S + Tt) % 80.0) < 40.0; BC[mask & ky] = lin(D['hazY']); BC[mask & ~ky] = lin(D['hazK']); RO[mask] = 0.55; HGT[mask] = 0.3; ROLE[mask] = 'hazard'
term = b & VERT & (PIECE == 'SM_W04_Hub_Terminal') & (NRM[:, 1] < -0.9) & (dt_ < 60); chevron(term)
arm = b & (PIECE == 'SM_W04_Hub_SupplyArm'); C_ = C.load('SM_W04_Hub_SupplyArm'); xlo, xhi = C_['UE'][:, 0].min(), C_['UE'][:, 0].max(); tip = arm & ((P[:, 0] - xlo < 120) | (xhi - P[:, 0] < 120)); chevron(tip)
# ---- dark structural steel: raised ribs; solar boom rings
dk = dark.copy(); BC[dk] = lin(D['dark']) * (1 + 0.04 * (_h(np.floor(S[dk] / 300), np.floor(Tt[dk] / 300), pid[dk], seed=5) - 0.5))[:, None]; RO[dk] = 0.5; ROLE[dk] = 'dark'
boom = dk & (PIECE == 'SM_W04_Hub_SolarBoom'); rib = dk & ~boom & VERT & ((S % 160.0) < 22.0); ring = boom & ((P[:, 1] % 150.0) < 24.0)
for r_ in (rib, ring): BC[r_] = lin(D['rib']); RO[r_] = 0.45; HGT[r_] = 0.8; ROLE[r_] = 'rib'
# cargo door panel and its hazard sill on each bay's pad-facing side (the dark cladding layer of the bay)
bay = (struct | dark) & VERT & (PIECE == 'SM_W04_Hub_CargoBay') & (NRM[:, 1] < -0.9); door = bay & (np.abs(ds - W_ / 2) < W_ * 0.3) & (dt_ > 60) & (dt_ < Hh * 0.78)
BC[door] = lin(D['door']) * pv[door, None]; RO[door] = 0.6; HGT[door] = -0.6; ROLE[door] = 'door'; dfr = door & ((np.abs(np.abs(ds - W_ / 2) - W_ * 0.3) < 18) | (np.abs(dt_ - Hh * 0.78) < 18)); BC[dfr] = lin(D['trim']); HGT[dfr] = 0.4
sill = bay & (np.abs(ds - W_ / 2) < W_ * 0.3) & (dt_ <= 60) & (dt_ > 15); chevron(sill)
BC[glass] = lin((0.30, 0.34, 0.37)); RO[glass] = 0.2; ROLE[glass] = 'glass'
# ---------------------------------------------------------------- normal (DirectX) from the height field, per texel scale, gradients only inside one face
HIMG = np.full((RES, RES), np.nan, np.float32); HIMG[ys, xs] = HGT * D['normalDepthCm']; FIMG = np.full((RES, RES), -1, np.int64); FIMG[ys, xs] = MID * 100000 + FID
def nb(dy, dx):
    yy = np.clip(ys + dy, 0, RES - 1); xx = np.clip(xs + dx, 0, RES - 1); same = FIMG[yy, xx] == FIMG[ys, xs]; return np.where(same, HIMG[yy, xx], HIMG[ys, xs])
dhx = (nb(0, 1) - nb(0, -1)) / (2 * CMT); dhy = (nb(1, 0) - nb(-1, 0)) / (2 * CMT)            # image y grows with -v
nts = np.stack([-dhx, dhy, np.ones(n)], 1); nts /= np.linalg.norm(nts, axis=1, keepdims=True)    # tangent space (+u, +v, n): dh/dv = -dh/dy_img
NDX = np.stack([nts[:, 0], -nts[:, 1], nts[:, 2]], 1) * 0.5 + 0.5                                  # DirectX: green = -y
# ---------------------------------------------------------------- gutter fill (jump flood) and write
def jfa(mask):
    near_ = np.full((RES, RES, 2), -1, np.int32); yy0, xx0 = np.nonzero(mask); near_[yy0, xx0, 0] = yy0; near_[yy0, xx0, 1] = xx0; k = RES // 2; yy, xx = np.mgrid[0:RES, 0:RES]
    while k >= 1:
        best = near_.copy(); bd = np.where(best[..., 0] >= 0, (best[..., 0] - yy) ** 2 + (best[..., 1] - xx) ** 2, 1 << 40)
        for dy in (-k, 0, k):
            for dx in (-k, 0, k):
                if dy == 0 and dx == 0: continue
                cand = np.full_like(near_, -1); ys0, ye0 = max(0, -dy), RES - max(0, dy); xs0, xe0 = max(0, -dx), RES - max(0, dx); cand[ys0:ye0, xs0:xe0] = near_[ys0 + dy:ye0 + dy, xs0 + dx:xe0 + dx]
                cd = np.where(cand[..., 0] >= 0, (cand[..., 0] - yy) ** 2 + (cand[..., 1] - xx) ** 2, 1 << 40); bb = cd < bd; best[bb] = cand[bb]; bd[bb] = cd[bb]
        near_ = best; k //= 2
    return near_
NEAR = jfa(cov)
def image(vals):
    im = np.zeros((RES, RES, vals.shape[1]), np.float32); im[ys, xs] = vals; return im[NEAR[..., 0], NEAR[..., 1]]
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)
for fn, arr in (('T_W06_Industrial_BC.png', np.round(srgb(np.clip(BC, 0, 1)) * 255)), ('T_W06_Industrial_N.png', np.round(NDX * 255)), ('T_W06_Industrial_ORM.png', np.round(np.stack([np.clip(AO, 0, 1), np.clip(RO, 0.04, 1), np.zeros(n)], 1) * 255))):
    Image.fromarray(np.clip(image(arr), 0, 255).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'textures', fn), optimize=True)
vt = VISF & ~glass; q = np.percentile(CMT[vt], [5, 50, 95]).round(2).tolist()
json.dump({'tag': TAG, 'design': D, 'covered': n, 'coveredFraction': round(n / RES / RES, 4), 'overlapTexels': overlap, 'visibleCmPerTexel_p5_p50_p95': q, 'texelsByRole': {r: int((ROLE == r).sum()) for r in sorted(set(ROLE.tolist()))},
           'hazardFractionOfStructure': round(float((ROLE == 'hazard').sum() / max(1, struct.sum())), 4), 'patchFraction': D['patch']}, open(os.path.join(WORK, 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('I6_TEX', TAG, 'covered', round(n / RES / RES, 3), 'overlap', overlap, 'cm/texel', q, {r: int((ROLE == r).sum()) for r in sorted(set(ROLE.tolist()))})

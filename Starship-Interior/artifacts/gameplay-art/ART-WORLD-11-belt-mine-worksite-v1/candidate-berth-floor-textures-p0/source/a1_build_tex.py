# MAIN711 berth floor private textures (Claude): T_W14_BerthLayout_BC (sRGB) + _ORM (linear masks), 2048^2, one sample over the whole
# 140 x 120 m pad (Engine Cube top UV0: u = x / 140 + .5 -> column, v = y / 120 + .5 -> row, row 0 = y -60), layout = the reviewed design
# (design-berth-floor-panels-p0/data/layout.json). Only W10 deck content is reused: its 16 plate colours / ORM values (per-cell medians) and its
# measured seam cross-profiles (BC relative per channel, ORM absolute). Joint centre lines are snapped to texel edges (<= half a texel).
# Each texel = mean of 4 x 4 sub-samples; inside a sub-sample the W10 seam profile is integrated exactly (piecewise-constant W10 texels).
# No shadows, ship, markings or frame lighting are used. Usage: python a1_build_tex.py <W10 BC> <W10 ORM> <layout.json> <out dir>
import sys, os, json
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
BCP, ORP, LJ, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); LAY = json.load(open(LJ, encoding='utf-8'))
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
BC = lin(np.asarray(Image.open(BCP).convert('RGB')).astype(float) / 255); ORM = np.asarray(Image.open(ORP).convert('RGB')).astype(float) / 255; TN = BC.shape[0]; TXM = TN / 24.0
cellBC = np.array([[np.median(BC[r * 256 + 20:r * 256 + 236, c * 256 + 20:c * 256 + 236].reshape(-1, 3), 0) for c in range(4)] for r in range(4)]).reshape(16, 3)
cellORM = np.array([[np.median(ORM[r * 256 + 20:r * 256 + 236, c * 256 + 20:c * 256 + 236].reshape(-1, 3), 0) for c in range(4)] for r in range(4)]).reshape(16, 3)
# seam profiles over W10 texel offsets o = -12..11 around the seam centre (texel edge 256): x-lines from the column seams, y-lines from row seams
O = np.arange(-12, 12)
def profiles(axis):
    relbc = []; orm = []
    for k in (256, 512, 768):
        for p0 in range(0, 4):
            band = slice(p0 * 256 + 40, p0 * 256 + 216)
            if axis == 'x': seg = BC[band, k - 12:k + 12]; interior = BC[band, k - 40:k - 20].mean(1, keepdims=True); oseg = ORM[band, k - 12:k + 12]
            else: seg = BC[k - 12:k + 12, band].transpose(1, 0, 2); interior = BC[k - 40:k - 20, band].mean(0)[:, None]; oseg = ORM[k - 12:k + 12, band].transpose(1, 0, 2)
            relbc.append((seg / interior).mean(0)); orm.append(oseg.mean(0))
    rb = np.mean(relbc, 0); ro = np.mean(orm, 0)
    rb[:6] = 1.0; rb[-6:] = 1.0                                             # beyond the bevels = plate interior
    return rb, ro
PX, OX = profiles('x'); PY, OY = profiles('y')
CB = {k: np.vstack([np.zeros((1, 3)), np.cumsum(v - (1.0 if k[0] == 'b' else 0.0), 0)]) for k, v in (('bx', PX), ('by', PY))}
def integ(s0, s1, prof, kind):
    # mean over [s0, s1) (W10 texel units, seam centre 0) of the piecewise-constant profile; outside -12..12 = interior
    a = np.clip(s0 + 12, 0, 24); b = np.clip(s1 + 12, 0, 24)
    def F(t):
        i = np.floor(t).astype(int); fr = t - i; i = np.clip(i, 0, 23); base = CB[kind][i]; return base + fr[..., None] * (prof[i] - 1.0)
    return 1.0 + (F(b) - F(a)) / np.maximum((s1 - s0), 1e-9)[..., None]
# layout with joints snapped to texel edges
N = 2048; DX, DY = 140.0 / N, 120.0 / N
snapx = lambda x: np.round((x + 70.0) / DX) * DX - 70.0; snapy = lambda y: np.round((y + 60.0) / DY) * DY - 60.0
XJ = snapx(np.array(LAY['bearing']['xJoints'])); YJ = snapy(np.array(LAY['bearing']['yJoints'])); SXJ = snapx(np.array(LAY['service']['xJoints']))
YB = float(snapy(np.array([LAY['service']['innerEdgeY']]))[0]); YO = 60.0; sp = LAY['splice']; S0, S1 = float(snapx(np.array([sp['x'] - sp['halfWidth']]))[0]), float(snapx(np.array([sp['x'] + sp['halfWidth']]))[0])
TONEI = lambda ix, iy: (ix * 5 + iy * 3) % 16
def texel_block(r0, r1):
    rows = np.arange(r0, r1); cols = np.arange(N); SS = 4; acc_bc = np.zeros((len(rows), N, 3)); acc_orm = np.zeros((len(rows), N, 3))
    for sy in range(SS):
        for sx in range(SS):
            x = -70.0 + (cols[None, :] + (sx + 0.5) / SS) * DX + 0 * rows[:, None]; y = -60.0 + (rows[:, None] + (sy + 0.5) / SS) * DY + 0 * cols[None, :]
            ay = np.abs(y); svc = ay >= YB; instrap = (x > S0) & (x < S1)
            # nearest x-line (signed distance) per zone, strap edges included in both zones
            XLb = np.r_[XJ, S0, S1]; XLs = np.r_[SXJ, S0, S1]
            dxb = x[..., None] - XLb[None, None]; dxs = x[..., None] - XLs[None, None]
            ib = np.argmin(np.abs(dxb), -1); is_ = np.argmin(np.abs(dxs), -1)
            dx = np.where(svc, np.take_along_axis(dxs, is_[..., None], -1)[..., 0], np.take_along_axis(dxb, ib[..., None], -1)[..., 0])
            YLb = np.r_[YJ, YB, -YB]; YLs = np.array([YB, -YB, YO, -YO])
            dyb = y[..., None] - YLb[None, None]; dys = y[..., None] - YLs[None, None]
            jb = np.argmin(np.abs(dyb), -1); js = np.argmin(np.abs(dys), -1)
            dy = np.where(svc, np.take_along_axis(dys, js[..., None], -1)[..., 0], np.take_along_axis(dyb, jb[..., None], -1)[..., 0])
            dy = np.where(instrap & (np.abs(np.abs(y) - YO) > 1.0), 99.0, dy)  # the strap runs through (outer pad edges kept)
            hx = DX / SS / 2 * TXM; hy = DY / SS / 2 * TXM
            rx = integ(dx * TXM - hx, dx * TXM + hx, PX, 'bx'); ry = integ(dy * TXM - hy, dy * TXM + hy, PY, 'by')
            ox_ = OX[np.clip(np.floor(dx * TXM + 12).astype(int), 0, 23)]; oy_ = OY[np.clip(np.floor(dy * TXM + 12).astype(int), 0, 23)]
            nearx = (np.abs(dx) * TXM <= np.abs(dy) * TXM)
            ix = np.where(svc, np.searchsorted(SXJ, x), np.searchsorted(XJ, x))
            iy = np.where(svc, np.where(y > 0, 7, 8), np.searchsorted(YJ, y))
            ti = np.where(instrap, sp['toneIndex'], TONEI(ix, iy))
            tone = cellBC[ti]; tormi = cellORM[ti]
            rel = np.where(nearx[..., None], rx, ry)
            inseam = np.where(nearx, np.abs(dx) * TXM < 6, np.abs(dy) * TXM < 6)
            orm = np.where(inseam[..., None], np.where(nearx[..., None], ox_, oy_), tormi)
            acc_bc += tone * rel; acc_orm += orm
    return acc_bc / SS ** 2, acc_orm / SS ** 2
BCo = np.zeros((N, N, 3)); ORo = np.zeros((N, N, 3))
for r0 in range(0, N, 64):
    b, o = texel_block(r0, r0 + 64); BCo[r0:r0 + 64] = b; ORo[r0:r0 + 64] = o
bc8 = np.clip(np.round(srgb(BCo) * 255), 0, 255).astype(np.uint8); orm8 = np.clip(np.round(ORo * 255), 0, 255).astype(np.uint8)
Image.fromarray(bc8, 'RGB').save(os.path.join(OUT, 'T_W14_BerthLayout_BC.png')); Image.fromarray(orm8, 'RGB').save(os.path.join(OUT, 'T_W14_BerthLayout_ORM.png'))
rep = {'size': [N, N], 'texelsPerMetre': [N / 140.0, N / 120.0], 'texelM': [DX, DY], 'w10TexelsPerMetre': TXM,
       'snappedJoints': {'bearingX': XJ.round(4).tolist(), 'bearingY': YJ.round(4).tolist(), 'serviceX': SXJ.round(4).tolist(), 'serviceInnerEdgeY': [-YB, YB], 'strapX': [S0, S1]},
       'w10': {'plateBCLinear': cellBC.round(4).tolist(), 'plateORM': (cellORM * 255).round(1).tolist(), 'seamRelBC_x': PX.round(3).tolist(), 'seamRelBC_y': PY.round(3).tolist(), 'seamORM_x': (OX * 255).round(0).tolist(), 'seamORM_y': (OY * 255).round(0).tolist()},
       'stats': {'bcMinMax': [int(bc8.min()), int(bc8.max())], 'ormR': [int(orm8[..., 0].min()), int(orm8[..., 0].max())], 'ormG': [int(orm8[..., 1].min()), int(orm8[..., 1].max())], 'ormB': [int(orm8[..., 2].min()), int(orm8[..., 2].max())]}}
json.dump(rep, open(os.path.join(OUT, 'build.json'), 'w'), indent=1); print('TEX_OK', json.dumps(rep['snappedJoints']), json.dumps(rep['stats']))

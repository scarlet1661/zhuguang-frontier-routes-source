# MAIN716 berth-door frame (Claude): same-light 720p before / after at the MAIN716 berth fixed observer (Counter716 normal shipping 720
# industrial-hall-berth.png, eye (-316,10760,4.5) -> (0,9905,79.5), FOV 76).
# Light = installed interior work lights (4 x 60 cd, inverse square, R 10 m, no shadows) + constant; per-piece RGB albedo (004 / 005 / 006 /
# 021) and the constant fitted on the REAL frame. After = real x M_after / M_before per pixel (3x3 subsamples, linear); unchanged pixels are
# bit-identical. Also writes a labelled source sheet (the full frames stay unannotated).
# Usage: python f3_render.py <out dir of f2> <views dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import f_common as C
OUTD, VW = sys.argv[1:3]; os.makedirs(VW, exist_ok=True); r = C.rows()
def load(k, npz=None):
    if npz is None:
        V, T, d, g = C.readfbx(C.SRC[k]); a = lambda nd: C.F_.value(nd.props[0]); LN = g.one('LayerElementNormal'); NN = a(LN.one('Normals')).reshape(-1, 3)
        NI = None
        for kk in LN.kids:
            if kk.name == 'NormalsIndex': NI = a(kk)
        N = (NN[NI] if NI is not None else NN).reshape(-1, 3, 3).mean(1)
    else:
        z = np.load(npz, allow_pickle=True); V, T, N = z['V'], z['F'], z['n'].mean(1)
    loc, M = C.pose(r[k]); Nu = N[:, [1, 0, 2]] @ M.T; Nu /= np.maximum(np.linalg.norm(Nu, axis=1), 1e-9)[:, None]
    return C.to_ue(V, r[k])[T], Nu
def buffers(objs):
    depth, oid, tri, cam = C.raster([o[0] for o in objs]); hit = oid >= 0; P = C.points(np.where(hit, depth, 1.0), cam); N = np.zeros(P.shape)
    for k, o in enumerate(objs): m = oid == k; N[m] = o[1][tri[m]]
    E = np.where(hit, C.irr(P, N), 0); return oid, tri, E
if __name__ == '__main__':
    keys = ['004', '005', '006', '021', 'floor']
    fl = np.array([[[-1200, 8000, -165], [1200, 8000, -165], [1200, 11300, -165]], [[-1200, 8000, -165], [1200, 11300, -165], [-1200, 11300, -165]]], float)
    floor = (fl, np.tile([0, 0, 1.0], (2, 1)))                                     # occluder only (station floor z -165)
    before = [load(k) for k in keys[:4]] + [floor]; after = [load('004', os.path.join(OUTD, 'after_raw.npz'))] + before[1:]
    ob, tb, Eb = buffers(before); oa, ta, Ea = buffers(after)
    img = np.asarray(Image.open(C.IMG).convert('RGB'), float) / 255; LIN = img ** 2.2; ss = 3
    down = lambda a: a.reshape(720, ss, 1280, ss, *a.shape[2:]).mean((1, 3))
    hud = np.zeros((720, 1280), bool); hud[612:696, 410:870] = True; hud[10:60, :] = True; hud[228:282, 580:700] = True
    # local calibration at the door (the global fit does not hold: r2 < 0): three real-frame surfaces next to the opening
    #   Y4 = 004 end faces (+y, old white strips), X4 = 004 corridor wall (-x / +x) with y > 9750, Y6 = 006 hall face (+y) |x| < 420, z 0..130
    depth_b, _, _, camb = C.raster([o[0] for o in before]); Pb = C.points(np.where(ob >= 0, depth_b, 1.0), camb)
    Nb = np.zeros(Pb.shape)
    for k, o in enumerate(before): m = ob == k; Nb[m] = o[1][tb[m]]
    def region(mask):
        cv = down(mask.astype(float)) > 0.999
        cv &= ~hud; return cv
    mY4 = region((ob == 0) & (Nb[..., 1] > 0.9)); mX4 = region((ob == 0) & (np.abs(Nb[..., 0]) > 0.9) & (Pb[..., 1] > 9750))
    mY6 = region((ob == 2) & (Nb[..., 1] > 0.9) & (np.abs(Pb[..., 0]) < 420) & (Pb[..., 2] > 0) & (Pb[..., 2] < 130))
    Ed = down(np.where(ob >= 0, Eb, 0)); L1 = LIN @ np.array([.2126, .7152, .0722])
    EY, EX, E6 = Ed[mY4].mean(), Ed[mX4].mean(), Ed[mY6].mean(); lY, lX, l6 = L1[mY4].mean(), L1[mX4].mean(), L1[mY6].mean()
    rr = lX / lY; A = (rr * EY - EX) / (1 - rr)
    al = {0: LIN[mY4].mean(0) / (EY + A), 2: LIN[mY6].mean(0) / (E6 + A)}
    for k in (1, 3):
        m = region(ob == k)
        if m.sum() > 10: al[k] = LIN[m].mean(0) / (Ed[m].mean() + A)
    fit = dict(method='local calibration at the door', A_lux=float(A), E=dict(end004=float(EY), corridor004=float(EX), hall006=float(E6)),
               lumLin=dict(end004=float(lY), corridor004=float(lX), hall006=float(l6)), pixels=dict(end004=int(mY4.sum()), corridor004=int(mX4.sum()), hall006=int(mY6.sum())),
               albedoLinRGB={keys[k]: al[k].tolist() for k in al})
    def M(o, E):
        out = np.zeros(o.shape + (3,))
        for k in al: m = o == k; out[m] = al[k][None] * (E[m] + A)[:, None]
        return out
    Ms_b, Ms_a = M(ob, Eb), M(oa, Ea)
    same = (oa == ob) & (np.abs(Ms_a - Ms_b).sum(-1) < 1e-9)                      # subsample unchanged -> keep the real pixel
    up = lambda a: np.repeat(np.repeat(a, ss, 0), ss, 1)
    realS = up(LIN)
    ok = (Ms_b.sum(-1) > 1e-9) & (oa != 4)                                          # relight ratio where the old surface is modelled
    subs = np.where(same[..., None], realS, np.where(ok[..., None], realS * Ms_a / np.maximum(Ms_b, 1e-9), Ms_a))   # else calibrated absolute
    subs = np.where(((oa == 4) | (oa < 0))[..., None] & ~same[..., None], realS, subs)                               # floor / background stay real
    aft = np.clip(down(subs), 0, 1); changed = down((~same).astype(float)) > 0
    aft = np.where(changed[..., None], aft, LIN)
    disp = lambda L: (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
    B8, A8 = disp(LIN), disp(aft)
    Image.fromarray(B8).save(os.path.join(VW, 'industrial-hall-berth_before_720.png')); Image.fromarray(A8).save(os.path.join(VW, 'industrial-hall-berth_after_720.png'))
    dd = np.abs(A8.astype(int) - B8.astype(int)).sum(2); yy, xx = np.nonzero(dd > 3)
    # luminance along the engineering measuring line y = 405 (left and right jamb), per surface
    z = np.load(os.path.join(OUTD, 'after_raw.npz'), allow_pickle=True); Fa = z['F']; Va = z['V']
    lum = lambda im: im.astype(float) @ [.2126, .7152, .0722]
    line = dict(before=[int(v) for v in lum(B8)[405, 380:860]], after=[int(v) for v in lum(A8)[405, 380:860]], x0=380)
    # surface kinds hit at y=405 in the after frame (majority of subsamples per pixel), using face normals of the new 004
    Nn = after[0][1]; kind = np.full(oa.shape, '', dtype=object)
    m4 = oa == 0; nn = Nn[ta[m4]]
    lab = np.where(np.abs(nn[:, 1]) > 0.9, 'face+y', np.where(np.abs(nn[:, 0]) > 0.9, 'wallX', np.where(np.abs(nn[:, 2]) > 0.9, 'z', 'reveal45')))
    kind[m4] = lab; kind[oa == 2] = '006'; kind[oa == 1] = '005'
    row = kind[405 * ss + 1, :]; seg = []; cur = None
    for x in range(1280):
        k = row[x * ss + 1]
        if k != (cur[0] if cur else None):
            if cur: seg.append(cur)
            cur = [k, x, x]
        else: cur[2] = x
    seg.append(cur); seg = [dict(surface=s[0], x=[s[1], s[2]], px=s[2] - s[1] + 1, lumAfter=int(np.median(lum(A8)[405, s[1]:s[2] + 1]))) for s in seg if s[0] and 380 <= s[1] <= 860]
    rep = dict(fit=fit, changedPx=int((dd > 3).sum()), bbox=[int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())] if len(xx) else None, measureLine405=seg)
    json.dump(rep, open(os.path.join(VW, 'render-report.json'), 'w'), indent=1); print(json.dumps(rep, indent=1))
    # labelled source sheet (working): crops 360-880 x 220-600 before / after, with source text
    sh = Image.new('RGB', (1060, 440), (30, 30, 30)); sh.paste(Image.fromarray(B8).crop((360, 220, 880, 600)), (0, 40)); sh.paste(Image.fromarray(A8).crop((360, 220, 880, 600)), (540, 40))
    dr = ImageDraw.Draw(sh); dr.text((6, 6), 'before: real Shipping 720p (Counter716/normal/shipping/720/industrial-hall-berth.png)', fill=(230, 230, 230))
    dr.text((546, 22), 'after: composite = real frame x relight ratio (CPU, installed 4 work lights)', fill=(230, 230, 230)); sh.save(os.path.join(VW, 'berth-door_before-after_crop_labelled.png'))

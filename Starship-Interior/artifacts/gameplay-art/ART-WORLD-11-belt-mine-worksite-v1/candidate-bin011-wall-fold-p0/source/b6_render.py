# 砾环 011 bin wall fold (Claude): same-light 720p before / after at berth-wide.
# Original material: every pixel that showed the -45 deg facet (faces 115/116) is re-cast (3x3 subsamples) against the new facet triangles;
# the paint is read from the REAL frame at the screen position of the same UV point on the old surface (UV0 is the facet's own map), then
# relit by S(new) / S(old), S = a*E_L1 + b*max(0,n.s)*vis_s + d (lightfit3.json; E_L1 = installed lamp, cone, inverse square, shadows).
# Single grey: every 011 wall pixel shaded by S alone with one constant albedo (before: installed facet; after: new facet).
# Usage: python b6_render.py <build out dir> <views dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import b1_survey as B, b2_light as B2, b3_fit as B3
BLD, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
FIT = json.load(open(os.path.join(HERE, 'lightfit3.json'))); co = FIT['coef']; SDIR = np.array(FIT['star']['toward'])
z = np.load(os.path.join(BLD, 'bin011_site.npz'), allow_pickle=True); TN, NN, newf = z['T'], z['N'], z['newfaces']
objs = B.scene(); T0 = objs['011']; ib = np.load(os.path.join(HERE, 'idbuf.npz')); names = json.loads(str(ib['names'])); oid, tri = ib['oid'], ib['tri']; K = names.index('011')
img = np.asarray(Image.open(B.IMG).convert('RGB'), np.float64) / 255.0; LIN = img ** 2.2
occl = np.concatenate([T0, objs['ladder691'], objs['bridge637']]); allt = np.concatenate([objs[k] for k in objs])
FT = TN[newf]; FN = NN[newf]                                  # new facet triangles (site), per-corner normals
fo = -np.cross(T0[:, 1] - T0[:, 0], T0[:, 2] - T0[:, 0]); fo /= np.linalg.norm(fo, axis=1)[:, None]
nF = fo[115]; p0F = T0[115, 0]
A_ = np.array([78.66025403784438, -95.0]); tq = (np.array([75.0, -98.66025403784438]) - A_) / np.linalg.norm(np.array([75.0, -98.66025403784438]) - A_); Wf = 5.176380902050409
nA, nB = np.array([0.866, -0.5, 0.0]), np.array([0.5, -0.866, 0.0])
def ncyl(s): n = nA[None] * (1 - s / Wf)[:, None] + nB[None] * (s / Wf)[:, None]; return n / np.linalg.norm(n, axis=1)[:, None]
def hit(O, D, tris):
    """nearest hit of rays O + t D with triangles: (t, tri index, barycentrics u, v)"""
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    pv = np.cross(D[:, None], e2[None]); det = (e1[None] * pv).sum(-1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det)
    tv = O[:, None] - v0[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1[None]); v = (D[:, None] * qv).sum(-1) * inv; t = (e2[None] * qv).sum(-1) * inv
    ok = np.nan_to_num((u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0), nan=0).astype(bool); t = np.where(ok, t, np.inf); j = t.argmin(1); r = np.arange(len(O))
    return t[r, j], j, u[r, j], v[r, j]
def S(Pts, N, vis_s, occ_l1):
    E = B2.irr(Pts, N, occ_l1); return co['a'] * E + co['b'] * np.maximum(0, N @ SDIR) * vis_s + co['d']
# --- pixels of the facet, 3x3 subsamples
ys, xs = np.nonzero((oid == K) & np.isin(tri, [115, 116])); SS = 3; off = (np.arange(SS) + .5) / SS
sx = (xs[:, None, None] + off[None, None, :]).repeat(SS, 1).reshape(-1); sy = (ys[:, None, None] + off[None, :, None]).repeat(SS, 2).reshape(-1)
R = B2.ray(sx, sy); O = np.repeat(B.EYE[None], len(R), 0)
# old surface point and new hit
t_old = ((p0F - B.EYE) @ nF) / (R @ nF); Pold = B.EYE + R * t_old[:, None]
th, j, u, v = hit(O, R, FT); fin = np.isfinite(th)
Pnew = np.where(fin[:, None], B.EYE + R * th[:, None], Pold)
Nnew = (FN[j, 0] * (1 - u - v)[:, None] + FN[j, 1] * u[:, None] + FN[j, 2] * v[:, None]); Nnew /= np.linalg.norm(Nnew, axis=1)[:, None]
sOld = (Pold[:, :2] - A_) @ tq; Nold = ncyl(sOld)
# UV point of the new hit on the old surface: orthographic projection onto the facet plane -> screen position of that point
Pproj = Pnew - nF[None] * ((Pnew - p0F) @ nF)[:, None]; xy, _ = B.proj(Pproj)
def bil(im, x, y):
    x = x - .5; y = y - .5; x0 = np.clip(np.floor(x).astype(int), 0, 1278); y0 = np.clip(np.floor(y).astype(int), 0, 718); fx = np.clip(x - x0, 0, 1)[:, None]; fy = np.clip(y - y0, 0, 1)[:, None]
    return (im[y0, x0] * (1 - fx) + im[y0, x0 + 1] * fx) * (1 - fy) + (im[y0 + 1, x0] * (1 - fx) + im[y0 + 1, x0 + 1] * fx) * fy
paint = bil(LIN, xy[:, 0], xy[:, 1])
# visibility: star (scene shadow map at old point + fold self-shadow), L1 (scene + fold)
vs_old = B3.shadow_map(allt, SDIR, Pold); l1_old = B2.shadow(Pold[::1], occl)
def selfshadow(P, d):
    th2, *_ = hit(P + d[None] * 0.005 if d.ndim == 1 else P + d * 0.005, np.repeat(d[None], len(P), 0) if d.ndim == 1 else d, FT); return np.isfinite(th2)
vs_new = vs_old * (~selfshadow(Pnew, SDIR))
dl = B2.MT[None] - Pnew; dl /= np.linalg.norm(dl, axis=1)[:, None]; l1_new = np.maximum(l1_old, selfshadow(Pnew, dl).astype(float))
Sold = S(Pold, Nold, vs_old, l1_old); Snew = S(Pnew, Nnew, vs_new, l1_new)
newlin = paint * (Snew / Sold)[:, None]
# subsamples still on the unchanged facet plane (frame faces, ratio 1) keep the real pixel itself, so untouched plate stays bit-identical
KINDS = json.load(open(os.path.join(BLD, 'fbx-report.json'), encoding='utf-8'))['faceKinds']; frame_j = np.array([KINDS[str(int(f_))] == 'frame' for f_ in newf])
onframe = ~fin | frame_j[j]; pix = np.repeat(LIN[ys, xs], SS * SS, 0); newlin = np.where(onframe[:, None], pix, newlin)
after = LIN.copy(); acc = newlin.reshape(len(xs), SS * SS, 3).mean(1); after[ys, xs] = acc
disp = lambda L: (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
Image.fromarray(disp(LIN)).save(os.path.join(OUT, 'berth-wide_material_before_720.png')); Image.fromarray(disp(after)).save(os.path.join(OUT, 'berth-wide_material_after_720.png'))
# --- single grey on all 011 wall pixels (one albedo), before and after
walls = [i for i in range(len(T0)) if abs(fo[i, 2]) < 1e-6 and T0[i][:, 2].min() < 4 and T0[i][:, 2].max() > 25]
gy, gx = np.nonzero((oid == K) & np.isin(tri, walls)); F = tri[gy, gx]; Rg = B2.ray(gx + .5, gy + .5)
tg = ((T0[F, 0] - B.EYE) * fo[F]).sum(1) / (Rg * fo[F]).sum(1); Pg = B.EYE + Rg * tg[:, None]
# per-corner smooth normal of the installed wall: radial normal of the 12-gon interpolated along the facet
def ncyl_any(P, f):
    a = T0[f]; zlo = a[:, :, 2].min(1); bot = [a[i][a[i][:, 2] == zlo[i]] for i in range(len(f))]
    out = np.zeros((len(f), 3))
    for i in range(len(f)):
        b = bot[i]; b = b[np.argsort(np.arctan2(b[:, 1] + 90, b[:, 0] - 70))] if len(b) == 2 else b
        if len(b) < 2: b = np.unique(a[i][:, :2], axis=0); b = np.column_stack([b, np.zeros(len(b))])
        q0, q1 = b[0][:2], b[-1][:2]; w = np.clip(np.dot(P[i, :2] - q0, q1 - q0) / np.dot(q1 - q0, q1 - q0), 0, 1)
        r0 = np.append(q0 - [70, -90], 0); r1 = np.append(q1 - [70, -90], 0); n = r0 / np.linalg.norm(r0) * (1 - w) + r1 / np.linalg.norm(r1) * w; out[i] = n / np.linalg.norm(n)
    return out
Ng = ncyl_any(Pg, F); vsg = B3.shadow_map(allt, SDIR, Pg); l1g = B2.shadow(Pg, occl)
grey_b = np.zeros((720, 1280)); grey_b[gy, gx] = S(Pg, Ng, vsg, l1g)
grey_a = grey_b.copy(); grey_a[ys, xs] = (Snew).reshape(len(xs), SS * SS).mean(1)
ALB = 0.75
def greyimg(G):
    out = img.copy(); m = G > 0; gv = np.clip(ALB * G[m] / FIT['coef']['a'] * FIT['coef']['a'], 0, 1) ** (1 / 2.2); out[m] = gv[:, None]; return (out * 255).round().astype(np.uint8)
Image.fromarray(greyimg(grey_b)).save(os.path.join(OUT, 'berth-wide_grey_before_720.png')); Image.fromarray(greyimg(grey_a)).save(os.path.join(OUT, 'berth-wide_grey_after_720.png'))
# --- measures: per new-face kind mean display in the after frame, changed px
kind = np.full(len(R), -1); kind[fin] = j[fin]
np.savez_compressed(os.path.join(OUT, 'render_buf.npz'), xs=xs, ys=ys, kind=kind.reshape(len(xs), SS * SS), Snew=Snew, Sold=Sold)
d8 = np.abs(disp(after).astype(int) - disp(LIN).astype(int)).sum(2); yy, xx = np.nonzero(d8 > 3)
print('changed px', int((d8 > 3).sum()), 'bbox', (int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())) if len(xx) else None)
rep = dict(changedPx=int((d8 > 3).sum()), bbox=[int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())], ratioByNewFace={})
for jj in range(len(FT)):
    m = fin & (j == jj)
    if m.any(): rep['ratioByNewFace'][int(newf[jj])] = dict(subsamples=int(m.sum()), px=round(m.sum() / 9, 1), meanRatio=round(float((Snew / Sold)[m].mean()), 3))
json.dump(rep, open(os.path.join(OUT, 'render-report.json'), 'w'), indent=1); print(json.dumps(rep))

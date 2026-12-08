# ART-GP-007-P2 (Claude): the shared 2048 texture set, generated in numpy from the LOD0 surface.  Every atlas texel is rasterised from its
# LOD0 triangle (world position, face normal, tangent frame, component, slot class, base polygon), then painted by rules written in
# assembly space: warm-grey "old reliable" hull plate, dark-steel drives, bright radiator fins, olive power hump, faded oxide-red ID
# accents (nose band, intake caps, fin tip), one hazard band on the barrel-port face, dark glass, recess and exhaust interiors.
# Small detail lives only in the normal map: panel seams, hatch outlines, radiator fins, vents, barrel rings (height field in cm with
# analytic 3D gradient -> per-triangle tangent space, DirectX green).  AO = Cycles CPU bake (p2_bake.py) x seam occlusion.
# Port mirror twins share the starboard texels, so only non-mirrored faces are rasterised.  Outputs (PNG, rows top-down):
#   T_GP007_BaseColor.png (sRGB), T_GP007_Normal.png (DirectX, linear), T_GP007_ORM.png (R AO, G roughness, B metal, linear),
#   T_GP007_EmissiveMask.png (exhaust interiors, linear, used only through the Exhaust slot with gain 0 by default).
# Usage: python p2_tex.py <work out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
OUT = sys.argv[1]; D = np.load(os.path.join(OUT, "lods.npz")); UV = np.load(os.path.join(OUT, "uvs.npz")); AO = np.load(os.path.join(OUT, "bake", "ao.npy"))
N_ = 2048; os.makedirs(os.path.join(OUT, "textures"), exist_ok=True)
IDS = ["hull", "drive_l", "drive_r", "drive_main", "sensor", "power", "cooling_l", "cooling_r", "weapon_body", "weapon_barrels", "weapon_door_l", "weapon_door_r"]
CI = {c: i for i, c in enumerate(IDS)}
def newell(P):
    n = np.zeros(3)
    for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    return n / np.linalg.norm(n)
# ---------------------------------------------------------------- triangles of LOD0 (non-mirrored faces) with per-triangle data
TR = {"P": [], "UV": [], "N": [], "comp": [], "slot": [], "role": [], "poly": [], "bevel": [], "base": []}
POLY = []                                                        # (component, LOD0 polygon world points, normal, feature edges, base polygon points)
for cid in IDS:
    k = "%s_L0" % cid; V, ls, lt, lv = D[k + "_V"], D[k + "_ls"], D[k + "_lt"], D[k + "_lv"]; tri, tp = D[k + "_tri"], D[k + "_tripoly"]
    uv, slot, mir, role, base = UV[k + "_uv"], UV[k + "_slot"], UV[k + "_mirror"], D[k + "_role"], D[k + "_base"]
    V2, ls2, lt2, lv2 = D["%s_L2_V" % cid], D["%s_L2_ls" % cid], D["%s_L2_lt" % cid], D["%s_L2_lv" % cid]
    pn = [newell(V[lv[s:s + t]]) for s, t in zip(ls, lt)]; bn = [newell(V2[lv2[s:s + t]]) for s, t in zip(ls2, lt2)]
    emap = {}
    for i, (s, t) in enumerate(zip(ls, lt)):
        vs = lv[s:s + t]
        for a, b in zip(vs, np.roll(vs, -1)): emap.setdefault((min(a, b), max(a, b)), []).append(i)
    p0 = len(POLY)
    for i, (s, t) in enumerate(zip(ls, lt)):
        vs = lv[s:s + t]; c = V[vs].mean(0); feats = []
        for a, b in zip(vs, np.roll(vs, -1)):
            fs = emap[(min(a, b), max(a, b))]
            if len(fs) != 2: continue
            j = fs[0] if fs[1] == i else fs[1]; cj = V[lv[ls[j]:ls[j] + lt[j]]].mean(0)
            if pn[i] @ pn[j] < math.cos(math.radians(12)) and (cj - c) @ pn[i] < 0: feats.append((V[a], V[b]))   # convex feature edge
        b_ = int(base[i]); bp = V2[lv2[ls2[b_]:ls2[b_] + lt2[b_]]]
        POLY.append((cid, V[vs], pn[i], feats, bp, bool(pn[i] @ bn[b_] < 0.9995)))
    for t3, p in zip(tri, tp):
        if mir[p]: continue
        TR["P"].append(V[lv[t3]]); TR["UV"].append(uv[t3]); TR["N"].append(pn[p]); TR["comp"].append(CI[cid]); TR["slot"].append(slot[p]); TR["role"].append(role[p])
        TR["poly"].append(p0 + p); TR["bevel"].append(POLY[p0 + p][5]); TR["base"].append(int(base[p]))
TR = {k: np.array(v) for k, v in TR.items()}; NT = len(TR["P"])
# per-triangle tangent frame (MikkTSpace-like: T along +u, bitangent sign from +v)
P0, P1, P2 = TR["P"][:, 0], TR["P"][:, 1], TR["P"][:, 2]; U0, U1, U2 = TR["UV"][:, 0], TR["UV"][:, 1], TR["UV"][:, 2]
e1, e2, d1, d2 = P1 - P0, P2 - P0, U1 - U0, U2 - U0; den = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; den = np.where(np.abs(den) < 1e-20, 1e-20, den)
Tg = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / den[:, None]; Bg = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / den[:, None]; Nn = TR["N"]
Tt = Tg - Nn * (Tg * Nn).sum(1, keepdims=True); Tt /= np.linalg.norm(Tt, axis=1, keepdims=True); sgn = np.sign((np.cross(Nn, Tt) * Bg).sum(1)); Bt = np.cross(Nn, Tt) * sgn[:, None]
# ---------------------------------------------------------------- rasterise into the atlas (pixel centres, v up; row 0 = v 0 here)
TID = np.full((N_, N_), -1, np.int64); BAR = np.zeros((N_, N_, 3)); clash = 0
for i in range(NT):
    q = TR["UV"][i] * N_; x0, x1 = int(max(0, math.floor(q[:, 0].min()))), int(min(N_ - 1, math.ceil(q[:, 0].max()))); y0, y1 = int(max(0, math.floor(q[:, 1].min()))), int(min(N_ - 1, math.ceil(q[:, 1].max())))
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); a, b, c = q
    dd = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(dd) < 1e-12: continue
    l0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / dd; l1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / dd; l2 = 1 - l0 - l1
    m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
    if not m.any(): continue
    sub = TID[y0:y1 + 1, x0:x1 + 1]; clash += int(((sub >= 0) & m & (sub != i)).sum()); sub[m] = i
    BAR[y0:y1 + 1, x0:x1 + 1][m] = np.stack([l0, l1, l2], -1)[m]
cov = TID >= 0; yy, xx = np.nonzero(cov); t = TID[cov]; bw = BAR[cov]
P = (TR["P"][t] * bw[:, :, None]).sum(1); Nx = Nn[t]; comp = TR["comp"][t]; slot = TR["slot"][t]; role = TR["role"][t]; bev = TR["bevel"][t]; poly = TR["poly"][t]
M = len(t); ax = np.abs(P[:, 1])                                   # |y|: patterns are mirror symmetric
print("RASTER texels", M, "boundary clashes", clash, flush=True)
# ---------------------------------------------------------------- helpers
def vnoise(Q, scale, seed):
    q = Q / scale; i0 = np.floor(q).astype(np.int64); f = q - i0; f = f * f * (3 - 2 * f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                n = ((i0[:, 0] + dx) * 73856093) ^ ((i0[:, 1] + dy) * 19349663) ^ ((i0[:, 2] + dz) * 83492791) ^ (seed * 2654435761)
                n = (n ^ (n >> 13)) * 1274126177; h = ((n ^ (n >> 16)) & 0xffff) / 65535.0
                out = out + h * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    return out
Qs = np.stack([P[:, 0], ax, P[:, 2]], 1)                        # symmetric sample position
def C(*rgb): return np.array(rgb, float) / 255.0
H = np.zeros(M); G = np.zeros((M, 3))                            # height (cm, <= 0) and its 3D gradient
def groove(d, hw, depth, mask, mdir):
    a = mask & (np.abs(d) < hw); h = -depth * (0.5 + 0.5 * np.cos(np.pi * d / hw)); dh = depth * 0.5 * np.pi / hw * np.sin(np.pi * d / hw)
    w = a & (h < H); H[w] = h[w]; G[w] = dh[w, None] * (mdir[w] if mdir.ndim == 2 else mdir[None, :])
def plane(m, c, hw=.8, depth=.35, mask=None, sym=True):        # groove centred on m.(x,|y|,z) = c
    m = np.array(m, float); Qd = Qs if sym else P; d = Qd @ m - c; mm = np.tile(m, (M, 1))
    if sym: mm[:, 1] *= np.sign(P[:, 1] + 1e-12)                  # gradient back into the real (signed) frame
    groove(d, hw, depth, np.ones(M, bool) if mask is None else mask, mm)
isc = {c: comp == CI[c] for c in IDS}; side = np.abs(Nx[:, 1]) > .7; top = Nx[:, 2] > .7; bot = Nx[:, 2] < -.7; ext = slot == 0
order = np.argsort(poly, kind="stable"); up, start = np.unique(poly[order], return_index=True); GROUP = dict(zip(up, np.split(order, start[1:])))
def seg_dist(X, segs):                                           # min distance to segments and unit direction from the nearest one
    best = np.full(len(X), np.inf); grd = np.zeros((len(X), 3))
    for a, b in segs:
        ab = b - a; tt = np.clip(((X - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); v = X - (a + tt[:, None] * ab); dd = np.linalg.norm(v, axis=1)
        w = dd < best; best[w] = dd[w]; grd[w] = v[w] / np.maximum(dd[w, None], 1e-9)
    return best, grd
BD = np.full(M, np.inf); BG = np.zeros((M, 3)); ED = np.full(M, np.inf)   # distance to the P1 polygon boundary (inset outlines) / to convex feature edges (wear)
for p, idx in GROUP.items():
    Q = POLY[p][4]; BD[idx], BG[idx] = seg_dist(P[idx], list(zip(Q, np.roll(Q, -1, 0))))
    if POLY[p][3]: ED[idx] = seg_dist(P[idx], POLY[p][3])[0]
ED[bev & ext] = np.minimum(ED[bev & ext], .5)
def outline(mask, inset, hw=.8, depth=.35):                      # groove running 'inset' cm inside the P1 polygon outline
    dd = BD - inset; groove(dd, hw, depth, mask, BG)
# ---------------------------------------------------------------- normal-map detail (all on the exterior slot)
h_ = isc["hull"] & ext
for x in (-380, -270, -160, -50, 60, 170, 290, 470): plane((1, 0, 0), x, mask=h_)
plane((0, 1, 0), 35, mask=h_ & top & (P[:, 0] < 392)); plane((0, 1, 0), 30, mask=h_ & bot & (P[:, 0] < 392)); plane((0, 0, 1), -40, mask=h_ & side & (ax < 90))
for (xa, xb, za, zb) in ((100, 170, -75, -15),):                # side service hatch outline (both sides)
    m = h_ & side & (ax < 90) & (P[:, 0] > xa - 1) & (P[:, 0] < xb + 1) & (P[:, 2] > za - 1) & (P[:, 2] < zb + 1)
    for x in (xa, xb): plane((1, 0, 0), x, mask=m & (P[:, 2] >= za) & (P[:, 2] <= zb))
    for z in (za, zb): plane((0, 0, 1), z, mask=m & (P[:, 0] >= xa) & (P[:, 0] <= xb))
m = h_ & top & (P[:, 0] > -441) & (P[:, 0] < -319) & (ax < 31)  # aft dorsal hatch
for x in (-440, -320): plane((1, 0, 0), x, mask=m & (ax <= 30))
plane((0, 1, 0), 30, mask=m & (P[:, 0] >= -440) & (P[:, 0] <= -320))
pyl = h_ & (ax > 90) & (ax < 250); plane((0, 1, 0), 165, mask=pyl & (top | bot))
for cid in ("drive_l", "drive_r"):
    d_ = isc[cid] & ext
    for x in (-520, -430, -330, -230, -140, -92): plane((1, 0, 0), x, mask=d_)
    plane((0, 0, 1), -37.3, mask=d_ & side & (ax > 325))
dm = isc["drive_main"] & ext; plane((1, 0, 0), -505, mask=dm); plane((1, 0, 0), -545, mask=dm)
for cid in ("cooling_l", "cooling_r"):                           # radiator fins: 5 cm pitch, 4.5 cm clear border
    cm = isc[cid] & ext & side & (BD > 4.5); d = np.mod(P[:, 2] + 100.0, 5.0) - 2.5; groove(d, 1.1, .6, cm, np.array([0, 0, 1.0]))
pw = isc["power"] & ext; outline(pw & top & ~bev, 12.0)              # hatch outline 12 cm inside the hump top
vent =pw & ~top & ~bot & (np.abs(P[:, 0]) < 62) & (P[:, 2] > 30) & (P[:, 2] < 52)
d = np.mod(P[:, 0] + 200.0, 9.0) - 4.5; groove(d, 1.6, .9, vent, np.array([1.0, 0, 0]))
fin = isc["sensor"] & ext; plane((0, 0, 1), 62, mask=fin & side)
wb = isc["weapon_body"] & ext
for x in (200, 330): plane((1, 0, 0), x, mask=wb & (P[:, 0] < 425))
for cid in ("weapon_door_l", "weapon_door_r"): outline(isc[cid] & bot, 4.0, .7, .3)                # door panel inset line
br = isc["weapon_barrels"] & ext & (np.abs(Nx[:, 0]) < .5)
d = np.mod(P[:, 0] - 437.92 + 200.0, 4.0) - 2.0; groove(d, .9, .45, br & (P[:, 0] > 437.92 - 26), np.array([1.0, 0, 0]))
# ---------------------------------------------------------------- base colour / roughness / metal
nz1, nz2, nz3 = vnoise(Qs, 140.0, 1), vnoise(Qs, 35.0, 2), vnoise(Qs, 6.0, 3)
BC = np.tile(C(139, 133, 118), (M, 1)); RO = np.full(M, .62); ME = np.zeros(M)
def paint(mask, rgb, r, mt): BC[mask] = rgb; RO[mask] = r; ME[mask] = mt
paint(isc["drive_l"] | isc["drive_r"] | isc["drive_main"], C(74, 75, 78), .5, .6)
paint(isc["cooling_l"] | isc["cooling_r"], C(172, 174, 170), .30, 1.0)
paint(isc["power"], C(88, 92, 78), .55, 0.0)
paint(isc["weapon_body"] | isc["weapon_door_l"] | isc["weapon_door_r"], C(96, 93, 86), .58, 0.0)
paint(isc["weapon_barrels"], C(66, 68, 72), .36, .9)
red = C(130, 54, 40)
paint(isc["hull"] & ext & (P[:, 0] > 470) & (P[:, 0] < 528), red, .6, 0.0)                     # nose ID band
for cid in ("drive_l", "drive_r"): paint(isc[cid] & ext & (P[:, 0] > -92), red, .6, 0.0)          # intake caps
paint(fin & (P[:, 2] > 104), red, .6, 0.0)                                                       # fin tip
win = fin & side & (P[:, 2] > 84) & (P[:, 2] < 96) & (P[:, 0] > -245) & (P[:, 0] < -150); paint(win, C(24, 30, 36), .1, 0.0)
glass = isc["hull"] & (role == 2) & (slot == 0)
paint(glass & (BD > 4.5), C(22, 28, 34), .08, 0.0); paint(glass & (BD <= 4.5), C(139, 133, 118), .6, 0.0)
front = wb & (Nx[:, 0] > .7); stripe = (np.floor((P[:, 1] + P[:, 2] + 400.0) / 9.0) % 2 == 0)       # hazard band on the barrel-port face
paint(front & (BD > 2.5) & stripe, C(196, 160, 52), .55, 0.0); paint(front & (BD > 2.5) & ~stripe, C(36, 36, 36), .6, 0.0)
bore = isc["weapon_barrels"] & (role == 2); paint(bore, C(16, 16, 16), .7, 0.0)
rec = slot == 1; paint(rec, C(44, 44, 46), .75, .2)
exh = slot == 2; paint(exh, C(62, 56, 52), .55, 1.0)
heat = (isc["drive_l"] | isc["drive_r"]) & ext & (P[:, 0] < -541) | isc["drive_main"] & ext & (P[:, 0] < -575)
tx = np.clip((np.where(isc["drive_main"], -575.0, -541.0) - P[:, 0]) / 28.0, 0, 1)
BC[heat] = (C(118, 94, 66)[None] * (1 - tx[heat, None]) + C(72, 74, 104)[None] * tx[heat, None]); RO[heat] = .35; ME[heat] = 1.0
paint_ = (ME < .5) & ext & ~glass & ~win
var = 1.0 + 0.06 * (nz1 - .5) + 0.04 * (nz2 - .5); BC *= var[:, None]
nzw = .6 * vnoise(Qs, 11.0, 4) + .4 * vnoise(Qs, 3.5, 5)         # edge wear: thin (1.4 cm), broken up, partial
wear = ext & ~glass & ~win & ~bore & (ED < 1.4) & (nzw > .55) & ~(isc["cooling_l"] | isc["cooling_r"])
wf = np.clip(1 - ED / 1.4, 0, 1) * wear * np.clip((nzw - .55) / .1, 0, 1)
BC = BC * (1 - .4 * wf[:, None]) + C(152, 148, 140)[None] * (.4 * wf[:, None]); RO = RO - .2 * wf; ME = np.where(paint_, ME + .5 * wf, ME)
ao_b = AO[yy, xx]; gro = np.clip(-H / .35, 0, 1)
BC *= (0.80 + 0.20 * np.sqrt(np.clip(ao_b, 0, 1)))[:, None] * (1 - .30 * gro)[:, None]; RO = np.clip(RO + .12 * gro + .08 * (1 - ao_b), 0.04, 1)
AOc = np.clip(ao_b * (1 - .45 * gro), 0, 1)
EM = np.zeros(M)
for cid, x_exit, depth in (("drive_l", -568.88, 30.0), ("drive_r", -568.88, 30.0), ("drive_main", -600.0, 40.0)):
    s_ = exh & isc[cid]; f = np.clip((P[:, 0] - x_exit) / depth, 0, 1); EM[s_] = np.clip(f[s_], 0, 1) ** 1.6
EM[exh & (Nx[:, 0] < -.9)] = 1.0                                  # throats
# ---------------------------------------------------------------- tangent-space normal (DirectX: green = +bitangent component of -grad)
gs = G - Nx * (G * Nx).sum(1, keepdims=True); tt_, bb_ = Tt[t], Bt[t]
nts = np.stack([-(gs * tt_).sum(1), -(gs * bb_).sum(1), np.ones(M)], 1); nts /= np.linalg.norm(nts, axis=1, keepdims=True)
NM = np.stack([nts[:, 0], -nts[:, 1], nts[:, 2]], 1)              # OpenGL y -> DirectX
# ---------------------------------------------------------------- images: fill gutters by dilation, write PNG (top row = v 1)
def image(vals, fill):
    ch = vals.shape[1]; img = np.zeros((N_, N_, ch)); img[:] = fill; img[yy, xx] = vals; m = cov.copy()
    for _ in range(24):
        acc = np.zeros_like(img); cnt = np.zeros((N_, N_))
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sm = np.roll(m, (dy, dx), (0, 1)); acc += np.roll(img, (dy, dx), (0, 1)) * sm[..., None]; cnt += sm
        new = ~m & (cnt > 0); img[new] = acc[new] / cnt[new, None]; m |= new
    return img[::-1]
RING = np.full((N_, N_), 255, np.uint8); RING[cov] = 0; mm = cov.copy()   # 0 = LOD0 texel, k = k-th dilation ring, 255 = never filled
for k in range(1, 25):
    nb = np.zeros_like(mm)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): nb |= np.roll(mm, (dy, dx), (0, 1))
    new = nb & ~mm; RING[new] = k; mm |= new
np.save(os.path.join(OUT, "textures", "atlas-ring.npy"), RING)
def save(name, arr, mode):
    a = np.clip(arr * 255 + .5, 0, 255).astype(np.uint8); Image.fromarray(a[..., 0] if mode == "L" else a, mode).save(os.path.join(OUT, "textures", name), optimize=True)
save("T_GP007_BaseColor.png", image(np.clip(BC, 0, 1), (0.3, 0.3, 0.3)), "RGB")
nimg = image(NM, (0, 0, 1)); nimg /= np.linalg.norm(nimg, axis=2, keepdims=True); save("T_GP007_Normal.png", nimg * .5 + .5, "RGB")
save("T_GP007_ORM.png", image(np.stack([AOc, RO, ME], 1), (1.0, .6, 0.0)), "RGB")
save("T_GP007_EmissiveMask.png", image(EM[:, None], (0.0,)), "L")
REP = {"texels": int(M), "atlas": N_, "boundaryClashTexels": clash, "groovedTexels": int((H < -1e-3).sum()), "wornTexels": int((wf > 0).sum()),
       "nanTexels": int((~np.isfinite(nts).all(1)).sum() + (~np.isfinite(BC).all(1)).sum()),
       "emissiveTexels": int((EM > 0).sum()), "aoMean": round(float(ao_b.mean()), 4),
       "normalMap": {"convention": "DirectX (green = -OpenGL y)", "maxTiltDeg": round(float(np.degrees(np.arccos(nts[:, 2].min()))), 2)},
       "palette": {"hullPaint": [139, 133, 118], "driveSteel": [74, 75, 78], "radiator": [172, 174, 170], "powerOlive": [88, 92, 78], "weaponPaint": [96, 93, 86],
                   "barrel": [66, 68, 72], "idRed": [130, 54, 40], "hazard": [[196, 160, 52], [36, 36, 36]], "glass": [22, 28, 34], "recess": [44, 44, 46], "exhaust": [62, 56, 52]}}
json.dump(REP, open(os.path.join(OUT, "textures", "texture-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P2_TEX_OK", REP, flush=True)

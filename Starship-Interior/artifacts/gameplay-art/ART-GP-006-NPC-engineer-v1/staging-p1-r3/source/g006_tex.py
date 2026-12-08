# ART-GP-006-NPC engineer v1 (Claude): the single 2K texture set (BaseColor sRGB, DirectX tangent Normal, ORM linear) painted procedurally
# in UV space from the LOD0 rest geometry: every texel knows its bind-pose position (UE cm), normal, material zone, part and nearest bone,
# so seams, bands, pockets, face features and wear are placed in 3D and land correctly on every UV island. Detail relief is a height
# field (cm) turned into tangent-space normals with the UV-space gradient (T = +u, B = +v, green flipped for DirectX).
# Original design: slate blue-grey coverall with darker yoke / elbows / cuffs, orange high-visibility bands with a pale reflective
# strip (torso, upper arms, shins), chest pockets and a thigh pocket, front zip, olive webbing belt with back pouches, steel buckle,
# black rubber boots, orange rubber gloves, charcoal knit beanie, short dark hair and stubble. No text, logos or emissive parts.
# Usage: python g006_tex.py <texdata dir (texdata.npz, ao.npy)> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); N = 2048
D = np.load(os.path.join(SRC, "texdata.npz")); V, T, TL, UV, LN, ZONE, SHELL = D["V"], D["T"], D["TL"], D["UV"], D["LN"], D["ZONE"], D["SHELL"]
BN = list(D["BN"]); BH, BT = D["BH"], D["BT"]
# ---------------------------------------------------------------- rasterise LOD0 into a G-buffer (texel centres)
TID = np.full((N, N), -1, np.int32); BAR = np.zeros((N, N, 3), np.float32); overlap = 0; CMPP = np.zeros(len(T)); OVS = {}; OVT = {}
for t in range(len(T)):
    uv = UV[TL[t]] * [N, -N] + [0, N]; P3 = V[T[t]]
    a3 = 0.5 * np.linalg.norm(np.cross(P3[1] - P3[0], P3[2] - P3[0])); a2 = 0.5 * abs((uv[1, 0] - uv[0, 0]) * (uv[2, 1] - uv[0, 1]) - (uv[2, 0] - uv[0, 0]) * (uv[1, 1] - uv[0, 1]))
    CMPP[t] = math.sqrt(a3 / a2) if a2 > 1e-12 else 0.0
    if a2 < 1e-9: continue
    x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, N - 1), min(y1, N - 1)
    if x1 < x0 or y1 < y0: continue
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5); p = np.stack([xs, ys], -1)
    v0, v1, v2 = uv[1] - uv[0], uv[2] - uv[0], p - uv[0]; d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1; d20, d21 = v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
    b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den; b0 = 1 - b1 - b2; ins = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6)
    if not ins.any(): continue
    yy, xx = (ys[ins] - 0.5).astype(int), (xs[ins] - 0.5).astype(int); prev = TID[yy, xx]
    strict = (np.minimum(np.minimum(b0[ins], b1[ins]), b2[ins]) > 1e-3) & (prev >= 0); overlap += int(strict.sum())
    for pt in prev[strict]:
        OVS[(int(SHELL[pt]), int(SHELL[t]))] = OVS.get((int(SHELL[pt]), int(SHELL[t])), 0) + 1; OVT.setdefault(t, set()).add(int(pt))
    TID[yy, xx] = t; BAR[yy, xx] = np.stack([b0[ins], b1[ins], b2[ins]], -1)
M = TID >= 0; ti = TID[M]; b = BAR[M]
P = (V[T[ti]] * b[:, :, None]).sum(1); Nn = (LN[TL[ti]] * b[:, :, None]).sum(1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
Z, S, cm = ZONE[ti], SHELL[ti], CMPP[ti]; x, y, z = P[:, 0], P[:, 1], P[:, 2]; nx, ny, nz = Nn[:, 0], Nn[:, 1], Nn[:, 2]
REP = {"texels": int(M.sum()), "coverage": round(float(M.mean()), 4), "uvOverlapTexels": overlap, "uvOverlapByPartPair": {"%d-%d" % k_: v_ for k_, v_ in OVS.items()},
       "cmPerTexelMedian": round(float(np.median(cm)), 4),
       "uvOverlapTrianglePairsCm": [[[round(float(c), 1) for c in V[T[a]].mean(0)], [round(float(c), 1) for c in V[T[b_]].mean(0)]] for a, bs in list(OVT.items())[:40] for b_ in list(bs)[:1]]}
ZN = {"coverall": 0, "coverall_dark": 1, "hivis": 2, "boot": 3, "sole": 4, "glove": 5, "webbing": 6, "metal": 7, "skin": 8, "beanie": 9, "hair": 10, "eye": 11, "lip": 12, "pad": 13}
SN = ["body", "head", "boot_l", "boot_r", "glove_l", "glove_r", "belt", "collar", "pad_l", "pad_r"]
def seg(name):
    i = BN.index(name); h, tl = BH[i], BT[i]; d = tl - h; tt = np.clip(((P - h) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - (h + tt[:, None] * d), axis=1), tt
# nearest bone segment for the body shell -> limb class and position along the limb
LIMBS = ["pelvis", "spine_01", "spine_02", "neck_01", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r", "hand_l", "hand_r"]
DS = np.stack([seg(n)[0] for n in LIMBS], 1); TS = np.stack([seg(n)[1] for n in LIMBS], 1); k = DS.argmin(1); near = np.array(LIMBS)[k]; tpos = TS[np.arange(len(k)), k]
body = S == 0; torso = body & np.isin(near, ["pelvis", "spine_01", "spine_02", "neck_01", "clavicle_l", "clavicle_r"])
uarm = body & np.char.startswith(near, "upperarm"); larm = body & np.char.startswith(near, "lowerarm"); thigh = body & np.char.startswith(near, "thigh"); calf = body & np.char.startswith(near, "calf")
side = np.sign(y); side[side == 0] = 1
# ---------------------------------------------------------------- helpers
def hsh(i, j, k_, seed): return (np.sin(i * 12.9898 + j * 78.233 + k_ * 37.719 + seed * 4.581) * 43758.5453) % 1.0
def vnoise(Q, sc, seed=0.0):
    q = Q / sc; i0 = np.floor(q); f = q - i0; f = f * f * (3 - 2 * f); out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * hsh(i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz, seed)
    return out
def line(d, w): return np.exp(-(d / w) ** 2)
def ss(a, b, v): t_ = np.clip((v - a) / (b - a), 0, 1); return t_ * t_ * (3 - 2 * t_)
def rgb(c): return np.array(c, float) / 255.0
C = np.zeros((len(ti), 3)); H = np.zeros(len(ti)); R = np.full(len(ti), 0.8); MT = np.zeros(len(ti))
def paint(mask, col, rough=None, metal=None, mix=1.0):
    if np.isscalar(mix): C[mask] = C[mask] * (1 - mix) + rgb(col) * mix
    else: C[mask] = C[mask] * (1 - mix[mask, None]) + rgb(col) * mix[mask, None]
    if rough is not None: R[mask] = rough
    if metal is not None: MT[mask] = metal
n1, n2 = vnoise(P, 7.0, 1.0), vnoise(P, 1.3, 2.0)
# ---------------------------------------------------------------- coverall (body shell + collar)
COV, DARK, HIV, REFL = (80, 94, 104), (50, 58, 65), (214, 104, 32), (176, 180, 178)
cov = body | (S == SN.index("collar"))
paint(cov, COV, 0.84, 0.0)
yoke = (torso & (z > 134.5)) | (uarm & (tpos < 0.16)) | (S == SN.index("collar")); paint(yoke, DARK)
elbow = (larm & (tpos < 0.2)) | (uarm & (tpos > 0.88)); paint(elbow, DARK, mix=0.75)
cuff = larm & (tpos > 0.84); paint(cuff, DARK)
H += np.where(torso, -0.05 * line(z - 134.5, 0.13), 0) + np.where(uarm, -0.05 * line((tpos - 0.16) * 29.0, 0.13), 0) + np.where(larm, -0.05 * line((tpos - 0.84) * 26.0, 0.13), 0)
seat = torso & (x < -3) & (z > 80) & (z < 97); paint(seat, DARK, mix=0.45)
band_t = torso & (z > 124.0) & (z < 128.6); band_a = uarm & (tpos > 0.50) & (tpos < 0.66); band_l = calf & (z > 31.5) & (z < 36.5)
refl_t = torso & (z > 125.6) & (z < 127.0); refl_a = uarm & (tpos > 0.553) & (tpos < 0.607); refl_l = calf & (z > 33.3) & (z < 34.7)
paint(band_t | band_a | band_l, HIV, 0.72); paint(refl_t | refl_a | refl_l, REFL, 0.42)
H += np.where(torso, 0.04 * (ss(123.85, 124.15, z) - ss(128.45, 128.75, z)), 0) + np.where(calf, 0.04 * (ss(31.35, 31.65, z) - ss(36.35, 36.65, z)), 0)
H += np.where(uarm, 0.04 * (ss(0.495, 0.505, tpos) - ss(0.655, 0.665, tpos)), 0)
zip_ = torso & (x > 0) & (np.abs(y) < 0.45) & (z > 90) & (z < 143.5); plack = torso & (x > 0) & (np.abs(y) < 1.9) & (z > 90) & (z < 143.5)
paint(plack, (70, 82, 91), mix=0.6); paint(zip_, (36, 38, 40), 0.5); H += np.where(plack, -0.06 * line(np.abs(y) - 0.45, 0.15) - 0.03 * line(np.abs(y) - 1.9, 0.12), 0)
pull = torso & (x > 0) & (np.abs(y) < 0.8) & (z > 140.2) & (z < 143.2); paint(pull, (150, 150, 146), 0.38, 1.0); H += np.where(pull, 0.08, 0)
pk = torso & (nx > 0.3) & (z > 129.6) & (z < 139.4) & (np.abs(y) > 3.6) & (np.abs(y) < 11.6)
flap = pk & (z > 136.6); dpk = np.minimum.reduce([z - 129.6, 139.4 - z, np.abs(y) - 3.6, 11.6 - np.abs(y)])
paint(pk, (70, 83, 92), mix=0.7); paint(flap, (58, 69, 77), mix=0.8); H += np.where(pk, 0.06 + 0.06 * flap - 0.07 * line(dpk, 0.14) - 0.05 * line(z - 136.6, 0.12), 0)
tp = thigh & (side * ny > 0.55) & (z > 59) & (z < 73) & (x > -4) & (x < 6); dtp = np.minimum.reduce([z - 59, 73 - z, x + 4, 6 - x])
paint(tp, (70, 83, 92), mix=0.7); H += np.where(tp, 0.05 - 0.06 * line(dtp, 0.14) - 0.05 * line(z - 70.0, 0.12), 0)
sideseam = (torso | thigh | calf) & (np.abs(nx) < 0.06) & (np.abs(ny) > 0.8); H -= np.where(torso | thigh | calf, 0.05 * line(nx, 0.035) * (np.abs(ny) > 0.75), 0)
paint(sideseam, (44, 52, 58), mix=0.35)
grime = np.clip(0.16 * ss(48, 12, z) + 0.06 * (n1 - 0.5), 0, 0.3) * cov; C *= (1 - grime[:, None] * np.array([1.0, 1.0, 1.05]))
fade = cov & (z > 128) & (nz > 0.3); C[fade] *= 1.04
C[cov] *= (1 + 0.07 * (n1[cov] - 0.5) + 0.04 * (n2[cov] - 0.5))[:, None]; H += np.where(cov, 0.035 * (n1 - 0.5) + 0.02 * (n2 - 0.5), 0)
# ---------------------------------------------------------------- pads, belt, buckle, pouches
pad = (S == SN.index("pad_l")) | (S == SN.index("pad_r")); paint(pad, (46, 48, 50), 0.68); H += np.where(pad, 0.06 * np.cos(2 * np.pi * z / 1.6), 0)
belt = S == SN.index("belt"); web = belt & (Z == ZN["webbing"]); metal = Z == ZN["metal"]
pouch = web & (x < -11.2) & (z < 103.0)
paint(web, (90, 78, 51), 0.86); C[web] *= (1 + 0.05 * np.sin(2 * np.pi * z[web] / 0.5))[:, None]; H += np.where(web & ~pouch, 0.02 * np.sin(2 * np.pi * z / 0.5) - 0.05 * line(z - 100.0, 0.12) - 0.05 * line(z - 104.2, 0.12), 0)
flp = pouch & (z > 98.2); paint(flp, (74, 64, 42), mix=0.8); H += np.where(pouch, 0.05 * flp - 0.06 * line(z - 98.2, 0.13), 0)
paint(metal, (152, 152, 148), 0.38, 1.0); H += np.where(metal, -0.08 * ((np.abs(y) < 1.7) & (np.abs(z - 102.1) < 1.0)), 0)
# ---------------------------------------------------------------- boots and gloves
boot = (S == SN.index("boot_l")) | (S == SN.index("boot_r")); sole = Z == ZN["sole"]; upper = boot & ~sole
paint(upper, (36, 37, 39), 0.58); paint(sole, (25, 25, 25), 0.86)
rim = upper & (z > 23.3); paint(rim, (50, 51, 53), 0.62); H += np.where(upper, -0.06 * line(z - 23.3, 0.12), 0)
cap = upper & (x > 10.6) & (z < 8.5); R[cap] = 0.46; H += np.where(upper & (z < 8.5), -0.05 * line(x - 10.6, 0.14), 0)
H += np.where(sole, -0.05 * line(z - 1.15, 0.12), 0)
dust = boot & (z < 4.0); C[dust] = C[dust] * 0.7 + rgb((74, 71, 66)) * 0.3 * (0.6 + 0.4 * n2[dust, None])
glove = (S == SN.index("glove_l")) | (S == SN.index("glove_r"))
gt = np.where(S == SN.index("glove_l"), seg("hand_l")[1], seg("hand_r")[1])
paint(glove, (168, 80, 34), 0.52); gc = glove & (gt < 0.1); paint(gc, (128, 58, 24), mix=0.85); H += np.where(glove, -0.06 * line((gt - 0.1) * 17.0, 0.14), 0)
C[glove] *= (1 + 0.05 * (n2[glove] - 0.5))[:, None]
# ---------------------------------------------------------------- head: skin, face, hair, beanie
HC = np.array([1.0, 0.0, 161.0]); head = S == SN.index("head"); skin = head & (Z == ZN["skin"]); bean = head & (Z == ZN["beanie"])
paint(skin, (184, 136, 106), 0.55)
front = skin & (nx > 0.25)
for sy in (-1, 1):
    yc, zc = 3.3 * sy, 162.2; dy_, dz_ = y - yc, z - zc
    sock = front & (((dy_ / 2.1) ** 2 + (dz_ / 1.25) ** 2) < 1); C[sock] *= 0.9
    eye = front & (((dy_ / 1.35) ** 2 + (dz_ / 0.55) ** 2) < 1); paint(eye, (206, 196, 186), 0.25)
    iris = eye & ((dy_ ** 2 + dz_ ** 2) < 0.56 ** 2); paint(iris, (60, 43, 31), 0.25); pup = eye & ((dy_ ** 2 + dz_ ** 2) < 0.25 ** 2); paint(pup, (18, 14, 12))
    lid = front & (dz_ > 0.42) & (dz_ < 0.75) & (np.abs(dy_) < 1.45); paint(lid, (78, 50, 38), mix=0.9)
    by_ = np.abs(y); brow = front & (by_ > 1.4) & (by_ < 5.4) & (np.abs(z - (164.05 + 0.18 * (by_ - 1.4) - 0.05 * (by_ - 1.4) ** 2)) < 0.36) & (np.sign(y) == sy)
    paint(brow, (60, 43, 32), 0.7); H += np.where(brow, 0.03, 0)
lips = front & (np.abs(y) < 2.2) & (z > 153.9) & (z < 155.35); paint(lips, (158, 94, 82), 0.45, mix=0.8)
mouth = front & (np.abs(y) < 2.3) & (np.abs(z - 154.6) < 0.16); paint(mouth, (104, 56, 50), mix=0.9); H += np.where(front & (np.abs(y) < 2.3), -0.04 * line(z - 154.6, 0.12), 0)
cheek = front & (np.abs(y) > 3.4) & (np.abs(y) < 6.6) & (z > 157.0) & (z < 160.0); C[cheek] *= np.array([1.05, 0.97, 0.96])
nose = skin & (x > 9.6) & (np.abs(y) < 2.0) & (z > 156.4) & (z < 160.6); C[nose] *= np.array([1.05, 0.97, 0.96])
sw = ss(157.8, 155.8, z) * (x > HC[0] - 3.0) * ~lips * ~mouth * skin * 0.2          # light stubble shadow, soft upper edge
C = C * (1 - sw[:, None]) + rgb((104, 84, 72)) * sw[:, None] * (0.85 + 0.3 * n2[:, None])
hb = skin & (z > 155.6) & (z < 164.4) & (x < HC[0] - 3.6)                                # short hair at the back, below the beanie
sb = skin & (np.abs(y) > 6.6) & (x > HC[0] - 3.6) & (x < HC[0] + 0.6) & (z > 159.6) & (z < 164.4)   # narrow sideburns in front of the ears
hair = hb | sb; paint(hair, (46, 37, 30), 0.78); C[hair] *= (1 + 0.12 * (n2[hair] - 0.5))[:, None]
edge = skin & ~hair & (((x < HC[0] - 2.8) & (z > 155.6)) | ((np.abs(y) > 6.4) & (z > 159.2) & (x < HC[0] + 1.2))); C[edge] = C[edge] * 0.75 + rgb((80, 62, 50)) * 0.25
C[skin & ~hair] *= (1 + 0.05 * (n1[skin & ~hair] - 0.5))[:, None]
paint(bean, (54, 57, 60), 0.95); th_ = np.arctan2(y, x - HC[0]); s_arc = th_ * 10.5
cuffb = bean & (z < 165.25); rib = np.sin(2 * np.pi * s_arc / 0.75) * (1 - ss(167.5, 170.0, z))   # ribs fade out before they converge at the crown
H += np.where(bean, np.where(cuffb, 0.07, 0.045) * rib - 0.06 * line(z - 165.25, 0.15), 0)
C[bean] *= (1 + 0.03 * rib[bean, None] + 0.05 * (n2[bean, None] - 0.5))
REP["zonesTexels"] = {k_: int((Z == v_).sum()) for k_, v_ in ZN.items() if (Z == v_).any()}
# ---------------------------------------------------------------- write maps (dilate into the gutters first)
def to_img(vals, ch, fill):
    im = np.full((N, N, ch), fill, np.float32); im[M] = vals.reshape(-1, ch); return im
def dilate(im, mask, it=24):
    im = im.copy(); m = mask.copy()
    for _ in range(it):
        acc = np.zeros_like(im); cnt = np.zeros(m.shape, np.float32)
        for dy_, dx_ in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            sm = np.roll(m, (dy_, dx_), (0, 1)); si = np.roll(im, (dy_, dx_), (0, 1)); acc += si * sm[..., None]; cnt += sm
        grow = (~m) & (cnt > 0); im[grow] = acc[grow] / cnt[grow][:, None]; m = m | grow
    return im, m
BC, mm = dilate(to_img(np.clip(C, 0, 1), 3, 0.3), M); BC[~mm] = rgb(COV)
HH, _ = dilate(to_img(H, 1, 0.0), M); HH = HH[..., 0]
RR, _ = dilate(to_img(R, 1, 0.8), M); MM, _ = dilate(to_img(MT, 1, 0.0), M)
CM, _ = dilate(to_img(cm, 1, float(np.median(cm))), M); CM = np.maximum(CM[..., 0], 1e-3)
du = (np.roll(HH, -1, 1) - np.roll(HH, 1, 1)) * 0.5 / CM; dv = (np.roll(HH, 1, 0) - np.roll(HH, -1, 0)) * 0.5 / CM   # dh/du, dh/dv (v up = row up)
nrm = np.stack([-du, -dv, np.ones_like(du)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
NM = np.stack([0.5 + 0.5 * nrm[..., 0], 0.5 - 0.5 * nrm[..., 1], 0.5 + 0.5 * nrm[..., 2]], -1)          # DirectX: green = -B
AO = np.load(os.path.join(SRC, "ao.npy")); AO = np.clip(0.25 + 0.75 * AO, 0, 1)                        # soften the bind-pose AO
ORM = np.stack([AO, RR[..., 0], MM[..., 0]], -1)
def save(a, name): Image.fromarray(np.clip(np.round(a * 255), 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, name), optimize=True)
save(BC, "T_Engineer_BaseColor.png"); save(NM, "T_Engineer_Normal.png"); save(ORM, "T_Engineer_ORM.png")
tilt = np.degrees(np.arccos(np.clip(nrm[..., 2], -1, 1)))
REP.update({"normalTexelsTiltedOver10deg": int((tilt[M] > 10).sum()), "normalMaxTiltDeg": round(float(tilt[M].max()), 2), "aoMeanCovered": round(float(AO[M].mean()), 4),
            "roughnessRange": [round(float(R.min()), 3), round(float(R.max()), 3)], "metallicTexels": int((MT > 0.5).sum())})
json.dump(REP, open(os.path.join(OUT, "texture-report.json"), "w"), indent=1); print("G006_TEX_OK", REP)

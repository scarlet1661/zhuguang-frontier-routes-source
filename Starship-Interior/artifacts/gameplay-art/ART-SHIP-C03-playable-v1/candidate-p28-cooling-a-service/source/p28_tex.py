# ART-SHIP-C03 candidate-p28-cooling-a-service (Claude): private 1024 texture set for SM_C03_Cooling_A only (T_C03_CoolingA_BC / _N / _ORM)
# and the UV0 rule. Texel density follows what is legible at the service position (~1.2-2.5 m):
#   door island   (door + frame front faces, z 0..80)     2.5 texel/cm  -> wear around the pulls / latches, clean paint elsewhere
#   pull islands  (flange, hook, cup, keeper fronts)      10 texel/cm   -> screw heads, grip polish, hook / keeper contact wear
#   nameplate     (front face)                            12 texel/cm   -> engraved text, rivets
#   label bands   (two insulation bands, unwrapped)       10 texel/cm   -> supply / return colour, arrow, text
#   every other face: one flat swatch per role at 0.04 texel/cm (as P16), large paint faces stay clean
# Texels of the islands are computed from the 3D position they map to (no tiling, seams agree). Colours of the paint / metal / pad swatches are the
# P8 atlas values the installed A uses, so the unchanged faces keep their look.
import os, math
import numpy as np
import p28_geo as GEO
ATLAS = 1024
# ---- swatches (sRGB BC, ORM = AO, roughness, metallic; 0..255) ---------------------------------------------------------------------------
SW = {  # role: (BC, ORM)
    'paint': ((168, 174, 174), (255, 126, 0)), 'panel': ((140, 143, 141), (255, 163, 0)), 'door': ((140, 143, 141), (255, 163, 0)), 'frame': ((116, 119, 118), (255, 170, 0)),
    'edge': ((158, 161, 159), (255, 128, 0)), 'slit': ((18, 19, 20), (255, 235, 0)), 'metal': ((143, 145, 148), (254, 87, 255)), 'pad': ((21, 22, 23), (255, 235, 0)),
    'louvre': ((140, 143, 141), (255, 163, 0)), 'keeper': ((152, 152, 144), (255, 105, 255)), 'flange': ((178, 180, 182), (255, 82, 255)), 'cup': ((58, 60, 62), (255, 128, 255)),
    'channel': ((70, 72, 73), (255, 180, 0)), 'hinge': ((96, 98, 101), (255, 115, 255)), 'copper': ((184, 115, 80), (255, 90, 255)), 'tape': ((28, 28, 30), (255, 115, 0)),
    'rubber': ((30, 31, 33), (255, 235, 0)), 'brass': ((176, 140, 80), (255, 78, 255)), 'clamp': ((160, 163, 165), (255, 128, 255)), 'screw': ((120, 122, 125), (255, 100, 255)),
    'nameplate': ((196, 198, 200), (255, 96, 255)), 'label_0': ((40, 120, 170), (255, 128, 0)), 'label_1': ((210, 110, 40), (255, 128, 0))}
SWS, SWM = 40, 8                                                                   # swatch square size / margin (px)
SWATCH = {}
for k, name in enumerate(SW):
    r, c = divmod(k, 10); SWATCH[name] = (700 + r * (SWS + SWM) + SWS // 2, 24 + c * (SWS + SWM) + SWS // 2)   # centre (row, col)
SDENS = 0.04
# ---- islands: (row0, col0, rows, cols), mapping
DOOR_I = dict(r0=8, c0=8, dens=2.5, x0=-421.0, z1=81.0, w=182.0, h=82.0)             # x right, z down in the image
PULL_I = [dict(r0=8, c0=480 + i * 110, dens=10.0, x0=GEO.FLANGE[i][0] - 1.5, z1=80.5, w=11.0, h=19.0) for i in range(2)]
PLATE_I = dict(r0=230, c0=8, dens=12.0, x0=GEO.PLATE[0] - 0.5, z1=GEO.PLATE[3] + 0.5, w=17.0, h=9.0)
LABEL_I = [dict(r0=360 + i * 100, c0=8, dens=10.0, circ=2 * math.pi * 3.1, h=8.0, z1=92.0) for i in range(2)]
for d in [DOOR_I, PLATE_I] + PULL_I: d['rows'] = int(math.ceil(d['h'] * d['dens'])); d['cols'] = int(math.ceil(d['w'] * d['dens']))
for d in LABEL_I: d['rows'] = int(math.ceil(d['h'] * d['dens'])); d['cols'] = int(math.ceil((d['circ'] + 2.0) * d['dens']))
# UE is left-handed: seen from the aisle (looking +Y) screen right is -X, so image columns run along -X (text reads correctly)
def to_uv(row, col): return np.c_[np.asarray(col) / ATLAS, 1.0 - np.asarray(row) / ATLAS]
def xz_island(d, P):
    col = d['c0'] + (d['x0'] + d['w'] - P[:, 0]) * d['dens']; row = d['r0'] + (d['z1'] - P[:, 2]) * d['dens']; return to_uv(row, col), (row, col)
def xz_of(d, rr, cc):
    return d['x0'] + d['w'] - (cc + 0.5 - d['c0']) / d['dens'], d['z1'] - (rr + 0.5 - d['r0']) / d['dens']
def pull_of(P):
    cx, cz = P[:, 0].mean(), P[:, 2].mean()
    for i in range(2):
        if GEO.FLANGE[i][0] - 1.0 <= cx <= GEO.FLANGE[i][1] + 1.0 and 62.0 <= cz <= 80.5: return i
    return -1

def island_of(face):
    """which island a face maps to, or None (swatch)"""
    P = np.array(face['P'], float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n); role = face['role']; front = n[1] < -0.99
    if role.startswith('label_'): return ('label', int(role[-1]))
    if role == 'nameplate' and front: return ('plate', 0)
    if role in ('flange', 'keeper', 'cup') and front and pull_of(P) >= 0: return ('pull', pull_of(P))
    if role in ('door', 'frame') and front and P[:, 2].max() <= 81.0 and P[:, 0].min() >= -421.0 and P[:, 0].max() <= -239.0: return ('door', 0)
    return None

def uv_of(face):
    """UV0 corners for one face (UE corner order) + bookkeeping"""
    P = np.array(face['P'], float); isl = island_of(face)
    if isl is None:
        r, c = SWATCH[face['role']]; n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n); cen = P.mean(0)
        t1 = P[1] - P[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); du = (P - cen) @ t1 * SDENS; dv = (P - cen) @ t2 * SDENS
        off = float(max(np.abs(du).max(), np.abs(dv).max())); assert off + 2 <= SWS // 2, (face['role'], off)
        return to_uv(r + 0.5 + dv, c + 0.5 + du), ('swatch', face['role'], SDENS)
    kind, i = isl
    if kind == 'door': uv, (row, col) = xz_island(DOOR_I, P); d = DOOR_I
    elif kind == 'pull': uv, (row, col) = xz_island(PULL_I[i], P); d = PULL_I[i]
    elif kind == 'plate': uv, (row, col) = xz_island(PLATE_I, P); d = PLATE_I
    else:
        d = LABEL_I[i]; px, py = GEO.PIPES[i]; ang = np.arctan2(P[:, 1] - py, P[:, 0] - px)
        # seam at the back (+Y, against the channel wall); the front (-Y, aisle) in the middle; u runs with DEcreasing angle = screen right seen from the aisle
        t = ((math.pi / 2 - ang) % (2 * math.pi)) / (2 * math.pi)                    # 0 at the back, 0.5 at the front
        if t.max() - t.min() > 0.5: t = np.where(t < 0.5, t + 1.0, t)               # face straddling the seam: continue past 1
        col = d['c0'] + 0.5 * d['dens'] + t * d['circ'] * d['dens']; row = d['r0'] + (d['z1'] - P[:, 2]) * d['dens']; uv = to_uv(row, col)
    assert (row >= d['r0'] - 1e-6).all() and (row <= d['r0'] + d['rows'] + 1e-6).all() and (col >= d['c0'] - 1e-6).all() and (col <= d['c0'] + d['cols'] + d['dens'] * 3 + 1e-6).all(), (kind, i, face['role'])
    return uv, (kind, i, d['dens'])

# ------------------------------------------------------------------ painting
def _noise(shape, seed, scale):
    rng = np.random.default_rng(seed); g = rng.random((shape[0] // scale + 2, shape[1] // scale + 2))
    from PIL import Image
    return np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((shape[1] + scale * 2, shape[0] + scale * 2), Image.BICUBIC), float)[scale:scale + shape[0], scale:scale + shape[1]] / 255.0
def paint(out_dir):
    from PIL import Image, ImageDraw, ImageFont
    BC = np.full((ATLAS, ATLAS, 3), 128.0); ORM = np.zeros((ATLAS, ATLAS, 3)); ORM[..., 0] = 255; ORM[..., 1] = 160; N = np.zeros((ATLAS, ATLAS, 3)); N[..., :] = (128, 128, 255)
    for name, (r, c) in SWATCH.items():
        bc, orm = SW[name]; h = SWS // 2 + SWM // 2; BC[r - h:r + h, c - h:c + h] = bc; ORM[r - h:r + h, c - h:c + h] = orm
    # door island: paint with wear around the pulls, a darker frame band, clean elsewhere
    d = DOOR_I; R0, C0 = d['r0'] - 4, d['c0'] - 4; rows, cols = d['rows'] + 8, d['cols'] + 8
    rr, cc = np.mgrid[R0:R0 + rows, C0:C0 + cols]; X, Z = xz_of(d, rr, cc)
    indoor = np.zeros(X.shape, bool)
    for a, b in GEO.DOORS: indoor |= (X > a) & (X < b) & (Z > GEO.DZ[0]) & (Z < GEO.DZ[1])
    bc = np.where(indoor[..., None], np.array(SW['door'][0], float), np.array(SW['frame'][0], float)); orm = np.where(indoor[..., None], np.array(SW['door'][1], float), np.array(SW['frame'][1], float))
    nz = _noise(X.shape, 5, 6); wear = np.zeros(X.shape)
    for i in range(2):
        cx = (GEO.CUPS[i][0] + GEO.CUPS[i][1]) / 2; cz = (GEO.CZ[0] + GEO.CZ[1]) / 2
        e = ((X - cx) / 7.0) ** 2 + ((Z - cz) / 8.5) ** 2; wear = np.maximum(wear, np.clip(1.2 - e, 0, 1) * (0.55 + 0.45 * nz))
        e2 = ((X - cx) / 4.5) ** 2 + ((Z - 76.0) / 2.5) ** 2; wear = np.maximum(wear, np.clip(1.0 - e2, 0, 1) * (0.5 + 0.5 * nz))   # door top edge under the hook
    wear = np.clip(wear, 0, 1) * indoor
    worn_bc = np.array([176, 179, 178], float); bc = bc * (1 - 0.75 * wear[..., None]) + worn_bc * (0.75 * wear[..., None])
    orm[..., 1] = orm[..., 1] * (1 - 0.55 * wear) + 95 * 0.55 * wear; orm[..., 2] = 255 * 0.35 * (wear > 0.65) * wear
    BC[R0:R0 + rows, C0:C0 + cols] = bc; ORM[R0:R0 + rows, C0:C0 + cols] = orm
    # pull islands: stainless flange with two screw heads and grip polish, hook tip wear, keeper contact wear, dark cup
    for i, d in enumerate(PULL_I):
        R0, C0 = d['r0'] - 3, d['c0'] - 3; rows, cols = d['rows'] + 6, d['cols'] + 6
        rr, cc = np.mgrid[R0:R0 + rows, C0:C0 + cols]; X, Z = xz_of(d, rr, cc)
        bc = np.empty(X.shape + (3,)); orm = np.empty(X.shape + (3,)); bc[:] = SW['flange'][0]; orm[:] = SW['flange'][1]
        brushed = _noise((X.shape[0], X.shape[1]), 11 + i, 2)[:, :1] * np.ones_like(X)       # horizontal brushing streaks
        bc *= (0.94 + 0.10 * brushed)[..., None]
        cx = (GEO.CUPS[i][0] + GEO.CUPS[i][1]) / 2
        incup = (X > GEO.CUPS[i][0]) & (X < GEO.CUPS[i][1]) & (Z > GEO.CZ[0]) & (Z < GEO.CZ[1])
        bc[incup] = SW['cup'][0]; orm[incup] = SW['cup'][1]
        grip = np.clip(1 - (((X - cx) / 2.6) ** 2 + ((Z - 72.6) / 1.0) ** 2), 0, 1)          # finger polish on the lip over the cup
        orm[..., 1] = orm[..., 1] * (1 - 0.6 * grip) + 40 * 0.6 * grip; bc += (grip * 18)[..., None]
        tip = np.clip(1 - (((X - cx) / 2.2) ** 2 + ((Z - 78.6) / 0.9) ** 2), 0, 1)           # hook tip rubbing the keeper
        orm[..., 1] = orm[..., 1] * (1 - 0.5 * tip) + 45 * 0.5 * tip; bc += (tip * 14)[..., None]
        kp = (X > GEO.KEEP[i][0]) & (X < GEO.KEEP[i][1]) & (Z > GEO.KZ[0]) & (Z < GEO.KZ[1]) & ~((X > GEO.HOOK[i][0]) & (X < GEO.HOOK[i][1]) & (Z < GEO.HZ[1]))
        bc[kp] = SW['keeper'][0]; orm[kp] = SW['keeper'][1]
        for sz in (GEO.FZ[0] + 0.9, 74.1):                                            # two pan-head screws (cross slot)
            sd = np.hypot(X - cx, Z - sz); ring = (sd < 0.55); bc[ring] = (128, 130, 133); orm[ring] = (255, 110, 255)
            edge = (sd > 0.45) & (sd < 0.6); bc[edge] *= 0.55
            slot = ring & ((np.abs(X - cx) < 0.07) | (np.abs(Z - sz) < 0.07)); bc[slot] = (40, 41, 43); orm[slot] = (180, 160, 255)
        BC[R0:R0 + rows, C0:C0 + cols] = np.clip(bc, 0, 255); ORM[R0:R0 + rows, C0:C0 + cols] = orm
    # nameplate: brushed aluminium, black engraved text, four rivets
    d = PLATE_I; R0, C0 = d['r0'] - 3, d['c0'] - 3; rows, cols = d['rows'] + 6, d['cols'] + 6
    im = Image.new('RGB', (cols, rows), SW['nameplate'][0]); dr = ImageDraw.Draw(im); FT = r'C:\Windows\Fonts\msyh.ttc'
    s = d['dens']; x1 = d['x0'] + d['w']; ox = lambda x: (x1 - x) * s + 3; oz = lambda z: (d['z1'] - z) * s + 3   # image left = +X (screen left from the aisle)
    dr.rectangle([ox(GEO.PLATE[1] - 0.5), oz(GEO.PLATE[3] - 0.5), ox(GEO.PLATE[0] + 0.5), oz(GEO.PLATE[2] + 0.5)], outline=(40, 42, 44), width=2)
    dr.text((ox(GEO.PLATE[1] - 1.6), oz(GEO.PLATE[3] - 0.9)), 'C-03 冷链机组 A', font=ImageFont.truetype(FT, 17), fill=(28, 29, 30))
    dr.text((ox(GEO.PLATE[1] - 1.6), oz(GEO.PLATE[3] - 3.4)), 'CU-A01 · R-454C', font=ImageFont.truetype(FT, 13), fill=(28, 29, 30))
    dr.text((ox(GEO.PLATE[1] - 1.6), oz(GEO.PLATE[3] - 5.4)), '检修前断电 · 回液压力 ≤ 1.2 MPa', font=ImageFont.truetype(FT, 10), fill=(28, 29, 30))
    for x in (GEO.PLATE[0] + 0.9, GEO.PLATE[1] - 0.9):
        for z in (GEO.PLATE[2] + 0.9, GEO.PLATE[3] - 0.9):
            dr.ellipse([ox(x) - 3.5, oz(z) - 3.5, ox(x) + 3.5, oz(z) + 3.5], fill=(120, 122, 125), outline=(60, 62, 64))
    a = np.asarray(im, float); ink = (a.sum(2) < 300)
    br = _noise((rows, cols), 21, 2)[:, :1] * np.ones((rows, cols)); a = np.where(ink[..., None], a, a * (0.95 + 0.08 * br)[..., None])
    BC[R0:R0 + rows, C0:C0 + cols] = a; o = np.empty((rows, cols, 3)); o[:] = SW['nameplate'][1]; o[ink] = (255, 170, 0); ORM[R0:R0 + rows, C0:C0 + cols] = o
    # label bands: colour band, white arrow (supply down / return up) and text facing the aisle (front = middle of the unwrap)
    for i, d in enumerate(LABEL_I):
        R0, C0 = d['r0'] - 3, d['c0'] - 3; rows, cols = d['rows'] + 6, d['cols'] + 6
        im = Image.new('RGB', (cols, rows), SW['label_%d' % i][0]); dr = ImageDraw.Draw(im)
        s = d['dens']; mid = 3 + 0.5 * s + 0.5 * d['circ'] * s                      # the aisle-facing front of the band (t = 0.5)
        dr.rectangle([0, 0, cols, 3 + 0.5 * s], fill=(235, 235, 230)); dr.rectangle([0, rows - 3 - 0.5 * s, cols, rows], fill=(235, 235, 230))
        down = (i == 0); ax_ = mid - 4.2 * s; top, bot = 3 + 1.2 * s, rows - 3 - 1.2 * s
        if down: tri = [(ax_ - 1.4 * s, bot - 2.0 * s), (ax_ + 1.4 * s, bot - 2.0 * s), (ax_, bot)]; shaft = [ax_ - 0.45 * s, top, ax_ + 0.45 * s, bot - 2.0 * s]
        else: tri = [(ax_ - 1.4 * s, top + 2.0 * s), (ax_ + 1.4 * s, top + 2.0 * s), (ax_, top)]; shaft = [ax_ - 0.45 * s, top + 2.0 * s, ax_ + 0.45 * s, bot]
        dr.rectangle(shaft, fill=(245, 245, 240)); dr.polygon(tri, fill=(245, 245, 240))
        dr.text((mid - 2.3 * s, 3 + 1.4 * s), '供液' if i == 0 else '回液', font=ImageFont.truetype(FT, 24), fill=(245, 245, 240))
        dr.text((mid - 2.3 * s, 3 + 4.6 * s), 'SUPPLY' if i == 0 else 'RETURN', font=ImageFont.truetype(FT, 13), fill=(245, 245, 240))
        BC[R0:R0 + rows, C0:C0 + cols] = np.asarray(im, float); o = np.empty((rows, cols, 3)); o[:] = SW['label_%d' % i][1]; ORM[R0:R0 + rows, C0:C0 + cols] = o
    os.makedirs(out_dir, exist_ok=True); save = lambda arr, n: Image.fromarray(np.clip(arr, 0, 255).round().astype(np.uint8)).save(os.path.join(out_dir, n))
    save(BC, 'T_C03_CoolingA_BC.png'); save(N, 'T_C03_CoolingA_N.png'); save(ORM, 'T_C03_CoolingA_ORM.png')
    return {'atlas': ATLAS, 'swatches': {k: dict(centre=list(v), BC=list(SW[k][0]), ORM=list(SW[k][1])) for k, v in SWATCH.items()},
            'islands': {'door': {k: DOOR_I[k] for k in ('r0', 'c0', 'rows', 'cols', 'dens')}, 'pull': [{k: d[k] for k in ('r0', 'c0', 'rows', 'cols', 'dens')} for d in PULL_I],
                        'nameplate': {k: PLATE_I[k] for k in ('r0', 'c0', 'rows', 'cols', 'dens')}, 'labels': [{k: d[k] for k in ('r0', 'c0', 'rows', 'cols', 'dens')} for d in LABEL_I]}}

if __name__ == '__main__':
    import sys
    print(paint(sys.argv[1]))

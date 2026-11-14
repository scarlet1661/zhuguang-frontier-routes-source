# ART-SHIP-C03 candidate-p20-exterior-finish (Claude, MAIN514): whole-ship paint and material hierarchy on the installed exterior atlas.
# Start = the installed P7-r1 BC / ORM, re-created byte for byte by the frozen reusable tool (p20_base.run). The paint is changed on the tool's own
# pre-wear arrays (BASE), then the frozen r1 wear rule runs again unchanged, so every chip texel stays bare metal at the same place and the low-Z
# rule holds. AO (ORM R) is the frozen P7 bake, unchanged. Normal map, FBX, UVs and slots are not touched. Every region is a smooth 3D function,
# no noise is added. Usage: python p20_tex.py <work dir> <attempt 1|2>
import sys, os, json, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import p20_base
WORK, ATTEMPT = sys.argv[1], int(sys.argv[2]); G = p20_base.run(WORK)
CAT, UE, NUE, n, ys, xs, RES = G['CAT'], G['UE'], G['NUE'], G['n'], G['ys'], G['xs'], G['RES']; lin, srgb, LOOK = G['lin'], G['srgb'], G['LOOK']
BC0, RO0, ME0 = (a.copy() for a in G['BASE'])
# ------------------------------------------------------------------ protected texels (kept exactly as the P7-r1 pre-wear values)
SEAL = np.zeros(n, bool); SEAL[G['i']] = True; assert SEAL.sum() == G['SEAL']['texels'], 'seal texel set not recovered'
_, _, _, _, WEAR = G['wear']('r1')                                                          # the r1 chip / halo texels
KEEP_CLASSES = ['canopy', 'frame', 'sill', 'nozzle', 'lip', 'radiator', 'louvre', 'tailcap']   # window borders, openings, thrust parts, machinery
PROT = SEAL | WEAR | np.isin(CAT, KEEP_CLASSES)
# ------------------------------------------------------------------ the P20 look
TEAL = (0.150, 0.440, 0.520)          # cold-chain accent (band + symbol), matte-satin paint on the insulation
HEAT = (0.125, 0.137, 0.148)          # heat collar ahead of the tail face (same family as the tail face)
MARK = (0.800, 0.810, 0.800)          # model mark
# attempt 1 (preview only): near-black anti-glare panel touching the canopy brow read as a longer windshield at whole-ship distance; aft coat x0.80 and the
# 37 cm symbol were too weak to read. Attempt 2: anti-glare panel in a deeper coat tone with a 10 cm coat gap, aft (drive) coat x0.62, symbol ring 50 cm.
SPEC = {1: {'coatRo': -0.10, 'insRo': +0.12, 'doorRo': +0.06, 'aftCoat': 0.80, 'band': (268.0, 296.0), 'collarX': -1555.0, 'antiGlare': (0.085, 0.100, 0.115), 'agStartX': 994.0,
            'symbol': {'ring': 37.0, 'ringHalf': 3.5, 'arm': 27.0, 'barHalf': 3.2, 'chev': (18.0, 11.0, 7.0), 'z': 120.0}},
        2: {'coatRo': -0.10, 'insRo': +0.12, 'doorRo': +0.06, 'aftCoat': 0.62, 'band': (268.0, 296.0), 'collarX': -1555.0, 'antiGlare': (0.130, 0.160, 0.185), 'agStartX': 1004.0,
            'symbol': {'ring': 50.0, 'ringHalf': 4.5, 'arm': 36.0, 'barHalf': 4.0, 'chev': (24.0, 15.0, 9.0), 'z': 125.0}}}[ATTEMPT]
DARK = SPEC['antiGlare']              # anti-glare panel ahead of the canopy
ss = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1)
EDGE = 1.2                                                                                  # half-texel-ish soft edge (cm), texel ~2.1 cm
def cover(d): return np.clip(0.5 - d / (2 * EDGE), 0, 1)                                   # d = signed distance (cm), < 0 inside
BC, RO, ME = BC0.copy(), RO0.copy(), ME0.copy(); REG = {}
def paint(mask_cov, rgb, ro, name, me=0.0):
    c = np.where(PROT, 0.0, mask_cov); k = c > 0
    cls = np.array([lin(np.array(LOOK[x][0])).mean() for x in CAT[k]])
    m = BC0[k].mean(1) / cls                                                                 # keep the existing tone / joint / groove modulation
    tgt = lin(np.array(rgb))[None, :] * m[:, None]
    BC[k] = BC[k] * (1 - c[k, None]) + tgt * c[k, None]; RO[k] = RO[k] * (1 - c[k]) + ro * c[k]; ME[k] = ME[k] * (1 - c[k]) + me * c[k]
    REG[name] = {'texels': int(k.sum()), 'full': int((c >= 0.999).sum())}
# 1. material response: satin coat, matte insulation (module skin + roof fairings), slightly matte door leaves (roughness only)
for cls_, d, nm in ((['coat'], SPEC['coatRo'], 'coatSatin'), (['reefer', 'fairing'], SPEC['insRo'], 'insulationMatte'), (['door'], SPEC['doorRo'], 'doorMatte')):
    s = np.isin(CAT, cls_) & ~PROT; RO[s] += d; REG[nm] = {'texels': int(s.sum()), 'roughnessStep': d}
# 2. propulsion block: deeper aft coat behind the module, and a dark heat collar ahead of the tail face
s = (CAT == 'coat') & (UE[:, 0] < -940) & ~PROT; BC[s] *= SPEC['aftCoat']; REG['aftCoatDeeper'] = {'texels': int(s.sum()), 'linearScale': SPEC['aftCoat']}
x1 = SPEC['collarX']; s = np.isin(CAT, ['coat', 'belly']); paint(np.where(s, cover(UE[:, 0] - x1), 0), HEAT, 0.58, 'heatCollar')
# 3. cockpit: anti-glare panel on the nose top, from the canopy front edge to the nose, tapering
x = UE[:, 0]; x0 = SPEC['agStartX']; w = 150 - 80 * ss(x0, 1200, x); d = np.maximum(np.abs(UE[:, 1]) - w, x0 - x)
s = (CAT == 'coat') & (NUE[:, 2] > 0.45) & (x > 980); paint(np.where(s, cover(d), 0) * ss(0.45, 0.6, NUE[:, 2]), DARK, 0.80, 'antiGlare')
# 4. cold-chain module: one band along both sides on the upper side facet, X -1235..35
z0, z1 = SPEC['band']; d = np.maximum.reduce([z0 - UE[:, 2], UE[:, 2] - z1, -1235 - x, x - 35])
s = (CAT == 'reefer') & (np.abs(NUE[:, 1]) > 0.8); paint(np.where(s, cover(d), 0), TEAL, 0.55, 'coldChainBand')
# 5. cold-chain symbol (original): ring + six-armed crystal with chevrons, centre X -50, Z 120, both sides
def segdist(q, a, b):
    a = np.asarray(a, float); b = np.asarray(b, float); ab = b - a; t = np.clip(((q - a) * ab).sum(1) / (ab * ab).sum(), 0, 1); return np.linalg.norm(q - (a + t[:, None] * ab), axis=1)
SY = SPEC['symbol']; SEGS = []
for k in range(6):
    a = math.radians(90 + 60 * k); u = np.array([math.cos(a), math.sin(a)]); p = np.array([-u[1], u[0]])
    SEGS.append(((0, 0), tuple(u * SY['arm'])))
    for sg in (1, -1): SEGS.append((tuple(u * SY['chev'][0]), tuple(u * SY['chev'][1] + sg * p * SY['chev'][2])))
def symbol_cov(q):
    r = np.linalg.norm(q, axis=1); dr = np.abs(r - SY['ring']) - SY['ringHalf']; ds = np.min([segdist(q, a, b) for a, b in SEGS], 0) - SY['barHalf']; return cover(np.minimum(dr, ds))
RS = SY['ring'] + SY['ringHalf'] + 3; s = (CAT == 'reefer') & (np.abs(NUE[:, 1]) > 0.9) & (np.abs(x + 50) < RS) & (np.abs(UE[:, 2] - SY['z']) < RS)
q = np.stack([(-50 - x) * np.sign(-UE[:, 1]), UE[:, 2] - SY['z']], 1); paint(np.where(s, symbol_cov(q), 0), TEAL, 0.55, 'coldChainSymbol')
# 6. model mark "C-03": squared stroke glyphs, H 56 cm, stroke 9 cm, reading toward the tail on both sides (port: -X, starboard: +X)
H, SW = 56.0, 9.0; CW = 0.6 * H; GAP = 0.2 * H
GLY = {'C': [((CW, H), (0, H)), ((0, H), (0, 0)), ((0, 0), (CW, 0))], '-': [((0.1 * CW, H / 2), (0.75 * CW, H / 2))],
       '0': [((0, 0), (CW, 0)), ((CW, 0), (CW, H)), ((CW, H), (0, H)), ((0, H), (0, 0))], '3': [((0, H), (CW, H)), ((CW, H), (CW, 0)), ((CW, 0), (0, 0)), ((0.3 * CW, H / 2), (CW, H / 2))]}
def mark_cov(q):
    best = np.full(len(q), 1e9); u0 = 0.0
    for ch in 'C-03':
        for a, b in GLY[ch]:
            inset = SW / 2; A = (u0 + inset + a[0] * (CW - SW) / CW, inset + a[1] * (H - SW) / H); B = (u0 + inset + b[0] * (CW - SW) / CW, inset + b[1] * (H - SW) / H)
            best = np.minimum(best, segdist(q, A, B))
        u0 += (0.85 * CW if ch == '-' else CW) + GAP
    return cover(best - SW / 2), u0 - GAP
_, MW = mark_cov(np.zeros((1, 2)))
XS, ZS = 780.0, 100.0                                                                       # port: text starts at X 780 and runs toward the tail
s = (CAT == 'coat') & (np.abs(NUE[:, 1]) > 0.9) & (x < XS + 5) & (x > XS - MW - 5) & (UE[:, 2] > ZS - 5) & (UE[:, 2] < ZS + H + 5)
u = np.where(UE[:, 1] < 0, XS - x, x - (XS - MW)); q = np.stack([u, UE[:, 2] - ZS], 1); paint(np.where(s, mark_cov(q)[0], 0), MARK, 0.42, 'modelMark')
# ------------------------------------------------------------------ re-apply the frozen r1 wear rule on the new pre-wear arrays, then the maps
G['BASE'] = (BC, RO, ME); BCn, ROn, MEn, Wn, Tn = G['wear']('r1'); bcn, ormn = G['maps'](BCn, ROn, MEn)
R1_BC, R1_ORM = G['R1_BC'], G['R1_ORM']
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
Image.fromarray(bcn, 'RGB').save(os.path.join(WORK, 'textures', 'T_C03_Exterior_BC.png'), optimize=True); Image.fromarray(ormn, 'RGB').save(os.path.join(WORK, 'textures', 'T_C03_Exterior_ORM.png'), optimize=True)
chg = (bcn != R1_BC).any(2) | (ormn != R1_ORM).any(2); FACE = G['FACE']; inside = chg & (FACE >= 0); gut = chg & (FACE < 0)
bare = (BCn == lin(np.array(G['BARE'][0]))).all(1) & Tn                                    # chip texels (bare metal)
CHK = {'wearRuleSameTexels': bool((Tn == WEAR).all()), 'wearStats': Wn,
       'chipTexelsByteIdenticalBC': bool((bcn[ys[bare], xs[bare]] == R1_BC[ys[bare], xs[bare]]).all()), 'chipTexelsByteIdenticalORM': bool((ormn[ys[bare], xs[bare]] == R1_ORM[ys[bare], xs[bare]]).all()),
       'protectedTexelsUnchanged': bool(((bcn[ys[PROT & ~Tn], xs[PROT & ~Tn]] == R1_BC[ys[PROT & ~Tn], xs[PROT & ~Tn]]).all()) and (ormn[ys[PROT & ~Tn], xs[PROT & ~Tn]] == R1_ORM[ys[PROT & ~Tn], xs[PROT & ~Tn]]).all()),
       'aoChannelUnchanged': bool((ormn[..., 0] == R1_ORM[..., 0]).all()), 'mapSize': list(bcn.shape), 'changedTexels': int(chg.sum()), 'changedInsideIslands': int(inside.sum()), 'changedInGutters': int(gut.sum())}
CHK['allWearTexelsByteIdentical'] = bool((bcn[ys[Tn], xs[Tn]] == R1_BC[ys[Tn], xs[Tn]]).all() and (ormn[ys[Tn], xs[Tn]] == R1_ORM[ys[Tn], xs[Tn]]).all())
# changed texels by class / region (inside islands)
cls_chg = {}
ci = chg[ys, xs]
for c in sorted(set(CAT)): cls_chg[c] = int((ci & (CAT == c)).sum())
CHK['changedByClass'] = cls_chg
# gutter texels only copy their nearest island texel (the frozen dilation)
NEAR = G['NEAR']; CHK['gutterFollowsNearestIsland'] = bool((bcn[gut] == bcn[NEAR[..., 0], NEAR[..., 1]][gut]).all() and (ormn[gut] == ormn[NEAR[..., 0], NEAR[..., 1]][gut]).all())
Image.fromarray((chg * 255).astype(np.uint8), 'L').save(os.path.join(WORK, 'data', 'changed-texels.png'), optimize=True)
json.dump({'attempt': ATTEMPT, 'spec': SPEC, 'colours': {'teal': TEAL, 'antiGlare': DARK, 'heatCollar': HEAT, 'mark': MARK}, 'regions': REG, 'checks': CHK,
           'protectedClasses': KEEP_CLASSES, 'protectedAlso': ['seal strips and long-crease trims (P7 seal set)', 'P7-r1 chip / primer texels'],
           'markLayout': {'text': 'C-03', 'heightCm': H, 'strokeCm': SW, 'widthCm': round(MW, 1), 'xStartCm': XS, 'zBottomCm': ZS},
           'symbolLayout': {'centreXZCm': [-50, SY['z']], 'ringRadiusCm': SY['ring'], 'armCm': SY['arm']}},
          open(os.path.join(WORK, 'data', 'tex-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P20_TEX', ATTEMPT, json.dumps({'regions': REG, 'checks': {k: v for k, v in CHK.items() if k != 'wearStats'}}))

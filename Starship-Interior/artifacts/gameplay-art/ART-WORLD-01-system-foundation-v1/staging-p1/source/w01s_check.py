# ART-WORLD-01-P1 validator (Claude, MAIN257 acceptance list): read only, CPU; exit 1 on any failure, 2 when the report path is refused.
# Recomputes from the frozen inputs, the package data and its own scratch copies (system temp, outside the package):
#   1 files          the deliverables are present (frames, boards, data, textures, editable scene, sources)
#   2 references     MAIN257 / MAIN258 / World258Policy / P0 / prep-p1 / MAIN253 snapshot at their pinned or recorded SHA
#   3 p0Source       reused P0 sources byte-identical to staging-p0/source
#   4 assetsBySha    every frozen asset named in layers-p1 still has its SHA (and the prep-p1 FBX index agrees)
#   5 sun            the five-port table from the contract formula AND World258Policy.solar_direction within 0.01 deg; full-rotation /
#                    NavigationRotation().Inverse() residual; free-look not an input
#   6 representation World258Policy body_view recomputed for the ports and the slice poses (angular size = 2 asin(r / d), weights sum 1)
#   7 projection     labelled test vectors, 20000-direction round trip, seam / pole measurements of the six P0 maps, P0 maps unchanged
#   8 qinghe         ownership / band / floor / region weight rules on the texel grid; shell under every band terrain triangle (own random
#                    barycentric samples, raw FBX mapped (-y, x, z)); far fill = terrain height at texel centres; terrain frame evidence
#   9 determinism    w01s_shots.py and w01s_qinghe.py re-run into a temp dir give byte-identical data / textures; two composites (HND-ext,
#                    PAD-cp) recomposed from the packaged near layers give the recorded pixel SHA
#  10 composites     holes 0, shell over near 0, horizon gaps <= 8 px in every shot / sequence frame / loaded probe; camera never inside
#                    the shell; rings off in every slice frame
#  11 layers         independent layer tiles carry only their own layer; rings experimental and off by default; quantum off by default;
#                    stars attitude only (identical star field from two positions 1000 km apart)
#  12 frozen         every referenced frozen package matches its SHA256SUMS
#  13 flagsAndModes  manifest flags false, report modes and mutated packages (frozen / package mode)
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python w01s_check.py <staging or work dir> <游戏 root> [--package] [--report <file>] [--fast]
import sys, os, json, csv, glob, math, shutil, tempfile, subprocess, hashlib, importlib.util, runpy
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv; FAST = '--fast' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside_dir(path, base):
    path, base = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(base))
    return path == base or path.startswith(base.rstrip('\\/') + os.sep)


def frozen_ancestor(path):
    d = os.path.dirname(os.path.realpath(path))
    while True:
        if os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


if REPORT and (inside_dir(REPORT, KIT) or frozen_ancestor(REPORT)):
    print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside_dir(REPORT, KIT) else frozen_ancestor(REPORT)))
    sys.exit(2)
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source-p1')
sys.path.insert(0, SRC)
import w01_common as C, w01_far as F
_spec = importlib.util.spec_from_file_location('fbx_raw_flight01', os.path.join(ROOT, C.FLIGHT01, 'source', 'fbx_raw.py'))
FR = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(FR)
PINS = {'main257': ('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json', 'f37cbdeec55cacf5dda29d923480a02acf39d0e32caa342d0670a933bfce829e'),
        'policy': ('Starship-Unreal-Lab/Tools/World258Policy.py', '0c0eb37a2da3c77bf770466d60ad00afcf5b6a3fa44ee885202c4ca120ba27d1'),
        'snapshot': C.SNAPSHOT}
P0R = C.KIT + '/staging-p0'; P0 = os.path.join(ROOT, P0R); PREP = os.path.join(ROOT, C.KIT + '/prep-p1')
P0_SUMS, PREP_SUMS = 'bab897a7732c8de2d946a654cf25fe2efe5ce22a1b01501c4f233560afc597f9', '00e3e9550ba5ed32a23c5308580e8ded6ff7cc39c0e0de6e448f191b9389aa38'
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sums_of(d):
    return {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}


J = lambda *p: json.load(open(os.path.join(KIT, *p), encoding='utf-8'))
try:
    LAY, MAT, TRN = J('data', 'layers-p1.json'), J('data', 'materials-p1.json'), J('data', 'transition-p1.json')
    SH, QH, QR = J('data', 'slice-shots.json'), J('data', 'qinghe-handoff.json'), J('data', 'qinghe-region.json')
    COMP = {m: J('data', 'slice-composites-%s.json' % m)['frames'] for m in ('shots', 'seq', 'probes', 'layers')}
except Exception as ex:
    check('dataReadable', False, error=repr(ex)); print('0/1'); sys.exit(1)
# 1 files
P0SRC = sorted(os.listdir(os.path.join(P0, 'source')))
need = ['data/%s.json' % n for n in ('layers-p1', 'materials-p1', 'transition-p1', 'qinghe-handoff', 'qinghe-region', 'slice-shots')] + \
       ['data/slice-composites-%s.json' % m for m in ('shots', 'seq', 'probes', 'layers')] + \
       ['textures/T_W01_qinghe_%s.png' % n for n in ('plateau_height', 'plateau_height_far', 'ownership', 'region_albedo')] + \
       ['frames/%s.png' % s['id'] for s in SH['shots']] + ['frames/SEQ_%s_%03d.png' % (v, f['frame']) for v in ('coc', 'ext') for f in SH['sequence']['frames']] + \
       ['frames/%s-%s.png' % (p['id'], t) for p in SH['probes'] for t in ('loaded', 'unloaded')] + ['frames/%s.png' % t for t in COMP['layers']] + \
       ['previews/W01S-%s' % n for n in ('1-approach-pairs.png', '2-dragged-views.png', '3-handoff.png', '4-layers.png', '5-sequence-sheet.png',
                                          'SEQ-descent-cockpit-720p.gif', 'SEQ-descent-external-720p.gif')] + \
       ['blend/W01S_qinghe_approach_scene.blend', 'near/HND-ext.npy', 'near/HND-ext_depth.npy', 'near/PAD-cp.npy', 'near/PAD-cp_depth.npy', 'reports/terrain-frame-check.json']
if FROZEN or PACKAGE:
    need += ['README.md', 'manifest.json', 'data/reuse-manifest.json', 'reports/check-modes.json'] + ['source/' + f for f in P0SRC] + \
            ['source/%s.py' % n for n in ('w01s_qinghe', 'w01s_terrain_frame', 'w01s_shots', 'w01s_atmo', 'w01s_near', 'w01s_region_bake', 'w01s_region', 'w01s_comp',
                                          'w01s_layers', 'w01s_boards', 'w01s_check', 'package_w01s')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
check('filesPresent', not mis, missing=mis[:8], required=len(need))
# 2 references
p2 = [k for k, (p, h) in PINS.items() if C.sha(os.path.join(ROOT, p)) != h]
p2 += [] if C.sha(os.path.join(P0, 'SHA256SUMS.txt')) == P0_SUMS and C.sha(os.path.join(PREP, 'SHA256SUMS.txt')) == PREP_SUMS else ['P0 / prep-p1 package']
for k in ('main257', 'main258', 'policy'):
    r = LAY['contracts'][k]
    if C.sha(os.path.join(ROOT, r['path'])) != r['sha256']:
        p2.append('%s changed since packaging' % k)
K = json.load(open(os.path.join(ROOT, PINS['main257'][0]), encoding='utf-8')); D = json.load(open(os.path.join(ROOT, LAY['contracts']['main258']['path']), encoding='utf-8'))
p2 += [] if K['acceptedP0']['sha256'] == P0_SUMS and D['prep']['sha256'] == PREP_SUMS and D['decisions']['D-body-render-path']['sourceSha256'] == PINS['policy'][1] else ['contract cross-references']
check('referencesAndBaseline', not p2, problems=p2)
# 3 reused P0 sources
p3 = [f for f in P0SRC if not os.path.isfile(os.path.join(SRC, f)) or C.sha(os.path.join(SRC, f)) != C.sha(os.path.join(P0, 'source', f))]
check('p0SourceReusedVerbatim', not p3, problems=p3[:6], files=len(P0SRC))
# 4 frozen assets by SHA (+ prep-p1 FBX index)
idx = {r['file']: r['sha256'] for r in csv.DictReader(open(os.path.join(PREP, 'data', 'p1-file-index.csv'), encoding='utf-8-sig'))}
p4, n4 = [], 0
for l in LAY['layers']:
    for a in l['assets']:
        p = a['path'] if not a.get('new') else None
        if p is None:
            if C.sha(os.path.join(KIT, a['path'])) != a['sha256']:
                p4.append(a['path'])
            continue
        n4 += 1
        if not os.path.isfile(os.path.join(ROOT, p)) or C.sha(os.path.join(ROOT, p)) != a['sha256'] or (p in idx and idx[p] != a['sha256']):
            p4.append(p)
p4 += [] if all(any(a['path'] == f for l in LAY['layers'] for a in l['assets']) for f in idx) else ['prep index file missing from layers-p1']
check('frozenAssetsBySha', not p4 and n4 >= 110, problems=p4[:6], assets=n4)
# 5 sun
_s = importlib.util.spec_from_file_location('World258Policy', os.path.join(ROOT, PINS['policy'][0])); POL = importlib.util.module_from_spec(_s); _s.loader.exec_module(POL)
LY = json.load(open(os.path.join(P0, 'data', 'system-layout.json'), encoding='utf-8')); LOC = {l['id']: l for l in LY['baseline']['snapshot']['locations']}
STAR = np.array(K['fixedEpoch']['primaryStar']['centerMetres']); p5, devs = [], {}
for row in K['sun']['ports']:
    fr = LOC[row['locationId']]['frame']; dd = C.unit(STAR - np.array(fr['origin']))
    dl = np.array([-dd @ np.array(fr['back']), dd @ np.array(fr['right']), dd @ np.array(fr['up'])]); pol = np.array(POL.solar_direction(STAR.tolist(), fr['origin'], fr)['toSunLocalUE'])
    a1 = math.degrees(math.acos(np.clip(dl @ np.array(row['toSunLocalUE']), -1, 1))); a2 = math.degrees(math.acos(np.clip(pol @ np.array(row['toSunLocalUE']), -1, 1)))
    fwd = -dl; pit = math.degrees(math.asin(fwd[2])); yaw = math.degrees(math.atan2(fwd[1], fwd[0]))
    a3 = max(abs(pit - row['lightRotatorDegrees']['pitch']), abs((yaw - row['lightRotatorDegrees']['yaw'] + 180) % 360 - 180))
    devs[row['locationId']] = round(max(a1, a2, a3), 9)
    if max(a1, a2, a3) > 0.01:
        p5.append(row['locationId'])


def rot(axis, a):
    x, y, z = C.unit(axis); c, s = math.cos(a), math.sin(a)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


fr = LOC['agri_surface']['frame']; dd = C.unit(STAR - np.array(fr['origin'])); dl0 = np.array([-dd @ np.array(fr['back']), dd @ np.array(fr['right']), dd @ np.array(fr['up'])]); resid = 0.0
for ax in ([0, 0, 1], [0, 1, 0], [1, 0, 0], [1, 1, 1], [0.3, -0.7, 0.2]):
    for k in range(0, 361, 5):
        Rn = rot(ax, math.radians(k)); rel_ = Rn.T @ dl0; resid = max(resid, float(np.linalg.norm(Rn @ rel_ - dl0)), float((-rel_) @ rel_ + 1.0))
p5 += [] if resid < 1e-9 and SH['sun']['freeLook'].startswith('camera rotation is not an input') else ['rotation / free-look']
check('sunDirections', not p5, problems=p5, maxDeviationDeg=max(devs.values()), perPort=devs, fullRotationResidual=resid)
# 6 representation
BOD = {b['id']: b for b in LY['proposed']['bodies']}
BC = {'agri_world': (BOD['agri_world']['centerMetres'], BOD['agri_world']['radiusMetres']), 'mining_moon': (BOD['mining_moon']['centerMetres'], BOD['mining_moon']['radiusMetres']),
      'warm_giant': (BOD['warm_giant']['centerMetres'], BOD['warm_giant']['radiusMetres']), 'primary_star': (K['fixedEpoch']['primaryStar']['centerMetres'], K['fixedEpoch']['primaryStar']['radiusMetres'])}
p6, n6 = [], 0


def cmp_rep(rec, p, fov, tag):
    global n6
    for bid, (c, r) in BC.items():
        e = rec[bid]; dist = float(np.linalg.norm(np.array(c) - p)); v = POL.body_view(r, dist, fov, 1920); n6 += 1
        if not v['valid']:
            continue
        phys = math.degrees(2 * math.asin(r / dist)); w = v['weights']
        if abs(e['angularDiameterDeg'] - phys) > 1e-5 or abs(v['angularDiameterDegrees'] - phys) > 1e-9 or abs(sum(w.values()) - 1) > 1e-9 or \
                any(abs(e['weights'][k] - w[k]) > 1e-5 for k in w) or abs(e['diameterPx']['1080p'] - v['unclippedOnAxisDiameterPixels']) > 1e-3:
            p6.append('%s/%s' % (tag, bid))


for lid in LOC:
    for key, fov in (('cockpitFOV76', 76.0), ('externalFOV52', 52.0)):
        cmp_rep(LAY['representation']['ports'][lid][key], np.array(LOC[lid]['frame']['origin']), fov, lid + key)
for s in SH['shots']:
    cmp_rep(LAY['representation']['slicePoses'][s['id']], np.array(s['camera']['position']), s['camera']['fovHDeg'], s['id'])
tiers = {lid: {b: LAY['representation']['ports'][lid]['cockpitFOV76'][b].get('tier') for b in ('agri_world', 'mining_moon', 'warm_giant')} for lid in LOC}
check('representationPolicy', not p6 and n6 == len(BC) * (2 * len(LOC) + len(SH['shots'])), problems=p6[:6], comparisons=n6, tiersCockpit=tiers)
# 7 projection + P0 maps
p7 = []


def lonlat(bn):
    return np.arctan2(-bn[..., 2], bn[..., 0]), np.arcsin(np.clip(bn[..., 1], -1, 1))


for t in MAT['projection']['testVectors']:
    lo, la = lonlat(np.array(t['bodyNormal'], float)); u, v = (lo + np.pi) / (2 * np.pi), (np.pi / 2 - la) / np.pi
    if abs(u - t['u']) > 1e-8 or abs(v - t['v']) > 1e-8:
        p7.append(t['label'])
rng = np.random.default_rng(91); dv = rng.normal(size=(20000, 3)); dv /= np.linalg.norm(dv, axis=1, keepdims=True); lo, la = lonlat(dv)
back = np.stack([np.cos(la) * np.cos(lo), np.sin(la), -np.cos(la) * np.sin(lo)], -1); rt = float(np.degrees(np.arccos(np.clip((back * dv).sum(1), -1, 1))).max())
p7 += [] if rt < 1e-5 and MAT['projection']['roundTripMaxErrorDeg'] < 1e-5 else ['roundtrip']
p0s = sums_of(P0)
for m in MAT['maps']:
    if m.get('reused') == 'P0 unchanged':
        relp = m['path'][len(P0R) + 1:]
        if p0s.get(relp) != m['sha256'] or C.sha(os.path.join(ROOT, m['path'])) != m['sha256'] or not m['mapChecks']['pass']:
            p7.append(m['path']); continue
        a = np.asarray(Image.open(os.path.join(ROOT, m['path']))).astype(float); a = (a if a.ndim == 3 else a[..., None])[..., :3]
        seam, adj = np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(np.diff(a, axis=1)).mean()
        if abs(seam - m['mapChecks']['seamMeanAbs']) > 1e-3 or abs(adj - m['mapChecks']['adjacentColumnMeanAbs']) > 1e-3 or not seam <= 1.5 * adj + 0.5:
            p7.append(m['path'] + ' seam')
for s_ in MAT['projection']['surfaceSamples']:
    b = BOD[s_['body']]; bn = np.asarray(b['bodyFrame']) @ np.array(s_['systemNormal']); lo, la = lonlat(bn)
    alb = F.sample_equirect(F.load_map(os.path.join(P0, 'textures', 'T_W01_%s_albedo.png' % s_['body'])), np.array([lo]), np.array([la]))[0]
    if np.abs(alb - np.array(s_['albedoLinearBilinear'])).max() > 1e-4 or abs((lo + np.pi) / (2 * np.pi) - s_['u']) > 1e-8:
        p7.append(s_['body'] + ' ' + s_['label'])
check('projectionAndMaps', not p7, problems=p7[:6], roundTripDeg=rt, reusedMaps=sum(1 for m in MAT['maps'] if m.get('reused') == 'P0 unchanged'))
# 8 Qinghe handoff rules, measured on the texture grid and the raw terrain
RULE = QH['rule']; HALF, BAND = RULE['squareHalf_m'], RULE['overlapBand_m']; EXT = QH['textures']['height']['extent_m']
HM = {k: np.asarray(Image.open(os.path.join(KIT, 'textures', f)), float) / 65535 * 4000 for k, f in (('l', 'T_W01_qinghe_plateau_height.png'), ('f', 'T_W01_qinghe_plateau_height_far.png'))}
OWN = np.asarray(Image.open(os.path.join(KIT, 'textures', 'T_W01_qinghe_ownership.png'))); RG = np.asarray(Image.open(os.path.join(KIT, 'textures', 'T_W01_qinghe_region_albedo.png')))
N = OWN.shape[0]; TX = 2 * EXT / N; tc = (np.arange(N) + 0.5) * TX - EXT; X, Y = np.meshgrid(tc, -tc); CH = np.maximum(np.abs(X), np.abs(Y)); p8 = []
exp_own = np.where(CH < HALF - BAND, 255, np.where(CH <= HALF, 128, 0))
p8 += [] if (OWN == exp_own).all() else ['ownership rule']
dout = np.hypot(np.maximum(np.abs(X) - HALF, 0), np.maximum(np.abs(Y) - HALF, 0)); t_ = np.clip(dout / RULE['falloffToSeaLevel_m'], 0, 1)
w_exp = np.where(CH <= HALF, 1.0, 1 - t_ * t_ * (3 - 2 * t_))
p8 += [] if np.abs(RG[..., 3] / 255.0 - w_exp).max() <= 0.5 / 255 + 1e-9 else ['region weight rule']
floor_ = QH['checks']['innerFloor_m']
p8 += [] if np.abs(HM['l'][CH < HALF - 500 - 2 * TX] - floor_).max() < 0.07 and abs(floor_ - (QH['terrainExtent']['zMin'] + 1000 - 50)) < 0.01 else ['inner floor']
p8 += [] if HM['l'].max() <= 4000 and HM['l'][dout > RULE['falloffToSeaLevel_m'] + TX].max() == 0 and HM['f'][dout > RULE['falloffToSeaLevel_m'] + TX].max() == 0 else ['sea level beyond falloff']


def hq(M, x, y):
    c = (x + EXT) / TX - 0.5; r = (EXT - y) / TX - 0.5; c0 = np.clip(np.floor(c).astype(int), 0, N - 2); r0 = np.clip(np.floor(r).astype(int), 0, N - 2); fc = c - c0; fr_ = r - r0
    return (M[r0, c0] * (1 - fc) + M[r0, c0 + 1] * fc) * (1 - fr_) + (M[r0 + 1, c0] * (1 - fc) + M[r0 + 1, c0 + 1] * fc) * fr_


tv, tt = [], []
for src in QH['sources']['terrain']:
    p = os.path.join(ROOT, src['file'])
    if C.sha(p) != src['sha256']:
        p8.append('terrain ' + src['file']); continue
    objs = FR.find(FR.parse_fbx(p), 'Objects')[0][2]
    for g in FR.find(objs, 'Geometry'):
        v = FR.find(g[2], 'Vertices')
        if not v:
            continue
        raw = np.array(v[0][1][0], float).reshape(-1, 3); vv = np.stack([-raw[:, 1], raw[:, 0], raw[:, 2]], 1); poly, cur = [], []
        for i in FR.find(g[2], 'PolygonVertexIndex')[0][1][0]:
            cur.append(i if i >= 0 else -i - 1)
            if i < 0:
                poly += [(cur[0], cur[j], cur[j + 1]) for j in range(1, len(cur) - 1)]; cur = []
        tt.append(np.array(poly) + sum(len(a) for a in tv)); tv.append(vv)
V = np.vstack(tv); TRI = np.vstack(tt); TVv = V[TRI]
band = TVv[np.maximum(np.abs(TVv[:, :, 0]), np.abs(TVv[:, :, 1])).max(1) >= HALF - 1200]
bw = np.random.default_rng(7193).dirichlet([1, 1, 1], 9); SP = np.einsum('kj,tjc->tkc', bw, band).reshape(-1, 3); SP = SP[np.maximum(np.abs(SP[:, 0]), np.abs(SP[:, 1])) <= HALF]
margin = SP[:, 2] + 1000 + (SP[:, 0] ** 2 + SP[:, 1] ** 2) / (2 * 6.0e6) - hq(HM['l'], SP[:, 0], SP[:, 1])
p8 += [] if margin.min() >= 14.9 else ['shell above band terrain by %.2f m' % -margin.min()]
# far fill: terrain height at a sample of texel centres (barycentric over the containing triangle)
rs = np.random.default_rng(11); ins = np.argwhere(CH <= HALF - TX); pick = ins[rs.choice(len(ins), 400, replace=False)]; ffd = []
a2, b2, c2 = TVv[:, 0, :2], TVv[:, 1, :2], TVv[:, 2, :2]; v0, v1 = b2 - a2, c2 - a2; d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1); den = d00 * d11 - d01 * d01
for r_, c_ in pick:
    px, py = tc[c_], -tc[r_]; v2 = np.array([px, py]) - a2; d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    with np.errstate(divide='ignore', invalid='ignore'):
        bv = (d11 * d20 - d01 * d21) / den; bwv = (d00 * d21 - d01 * d20) / den
    ok = (bv >= -1e-9) & (bwv >= -1e-9) & (1 - bv - bwv >= -1e-9); k_ = np.argmax(ok)
    z = (1 - bv[k_] - bwv[k_]) * TVv[k_, 0, 2] + bv[k_] * TVv[k_, 1, 2] + bwv[k_] * TVv[k_, 2, 2] + 1000 + (px * px + py * py) / (2 * 6.0e6)
    ffd.append(abs(z - HM['f'][r_, c_]))
p8 += [] if max(ffd) < 0.07 else ['far fill differs from terrain by %.3f m' % max(ffd)]
TF = J('reports', 'terrain-frame-check.json'); p8 += [] if TF['pass'] and TF['worstMaxAbsDiff_m'] <= 1e-3 and len(TF['chunks']) == 36 else ['terrain frame evidence']
check('qingheHandoff', not p8, problems=p8, minTerrainOverShell_m=round(float(margin.min()), 3), samples=len(SP), farFillMaxDiff_m=round(float(max(ffd)), 4))
# 9 determinism
p9 = []
if not FAST:
    tmp = tempfile.mkdtemp(prefix='w01s-check-')
    try:
        os.makedirs(os.path.join(tmp, 'data')); os.makedirs(os.path.join(tmp, 'reports')); shutil.copy2(os.path.join(KIT, 'reports', 'terrain-frame-check.json'), os.path.join(tmp, 'reports'))
        for tool in ('w01s_shots.py', 'w01s_qinghe.py'):
            r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(SRC, tool), SRC, ROOT, tmp], capture_output=True, text=True, encoding='utf-8')
            if r.returncode:
                p9.append(tool + ' exit %d' % r.returncode)
        for relp in ('data/slice-shots.json', 'data/qinghe-handoff.json', 'textures/T_W01_qinghe_plateau_height.png', 'textures/T_W01_qinghe_plateau_height_far.png', 'textures/T_W01_qinghe_ownership.png'):
            if not os.path.isfile(os.path.join(tmp, relp)) or C.sha(os.path.join(tmp, relp)) != C.sha(os.path.join(KIT, relp)):
                p9.append('rerun differs: ' + relp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    before = {f: C.sha(f) for f in glob.glob(os.path.join(KIT, '**', '*'), recursive=True) if os.path.isfile(f)} if (FROZEN or PACKAGE) else None
    sys.argv = ['w01s_comp.py', SRC, ROOT, KIT, 'verify']
    G = runpy.run_path(os.path.join(SRC, 'w01s_comp.py'), run_name='w01s_comp_verify')
    shots = {s['id']: s for s in SH['shots']}
    for tag in ('HND-ext', 'PAD-cp'):
        img, m = G['compose'](tag, shots[tag]['camera'])
        if m['pixelSha256'] != COMP['shots'][tag]['pixelSha256']:
            p9.append('recomposed %s differs' % tag)
    if before is not None and before != {f: C.sha(f) for f in glob.glob(os.path.join(KIT, '**', '*'), recursive=True) if os.path.isfile(f)}:
        p9.append('package changed while recomposing')
check('deterministicRerun', not p9 and not FAST, problems=p9, fast=FAST)
# 10 composites
p10 = []
allm = [('shot ' + k, v) for k, v in COMP['shots'].items()] + [('seq ' + k, v) for k, v in COMP['seq'].items()] + [('probe ' + k, v['loaded']) for k, v in COMP['probes'].items()]
for k, m in allm:
    cam = m['camera']
    if m['holes'] or m['shellOverNear'] or m['horizonGapPixels'] > 8 or m['rings'] or cam['aboveSeaLevel_m'] <= 0 or (cam['aboveShell_m'] is not None and cam['aboveShell_m'] <= 0):
        p10.append(k)
check('depthOwnershipAndHorizon', not p10 and len(allm) == len(SH['shots']) + 2 * len(SH['sequence']['frames']) + len(SH['probes']), problems=p10[:6], frames=len(allm),
      maxHorizonGapPixels=max(m['horizonGapPixels'] for _, m in allm))
# 11 layers, defaults, stars attitude only
p11 = []; Ly = COMP['layers']; byid = {l['id']: l for l in LAY['layers']}
p11 += [] if Ly['LAY-star']['pixels']['bodiesOther'] == 0 and Ly['LAY-star']['pixels']['shell'] == 0 and Ly['LAY-star']['pixels']['starDisc'] > 0 else ['star tile']
p11 += [] if Ly['LAY-agri']['pixels']['starDisc'] == 0 and Ly['LAY-agri']['pixels']['bodiesOther'] == 0 and Ly['LAY-agri']['pixels']['shell'] > 0 else ['agri tile']
p11 += [] if all(Ly[t]['pixels']['shell'] == 0 and Ly[t]['pixels']['bodiesOther'] > 0 for t in ('LAY-moon', 'LAY-giant')) else ['body tiles']
p11 += [] if Ly['LAY-giant']['rings'] is False and Ly['LAY-giant-rings']['rings'] is True and Ly['LAY-giant-rings']['ringPixelsVsRingsOff'] > 1000 else ['ring separability']
p11 += [] if byid['X-warm_giant-rings']['defaultEnabled'] is False and byid['Q-quantum-fx']['defaultEnabled'] is False and byid['F-starfield']['defaultEnabled'] is True else ['defaults']
p11 += [] if all(not m['rings'] for _, m in allm) else ['rings on in a slice frame']
cat = json.load(open(os.path.join(P0, 'data', 'starfield-catalog.json'), encoding='utf-8'))
sc_ = {'star': {'pos': [1e15, 0, 0], 'radius': 1.0, 'rgb': [1, 1, 1], 'limb': 0.6, 'discRadiance': 0.0, 'glare': 0.0, 'glareDeg': 1.0, 'irradiance': math.pi},
       'bodies': [], 'stars': cat['stars'], 'starGain': 0.5, 'band': {'pole': cat['galacticPole'], 'sigma': 10.8, 'gain': 0.004}}
rot_ = np.array(SH['shots'][0]['camera']['rotation'])
i1, _, _ = F.render(sc_, {'pos': [0.0, 0.0, 0.0], 'rot': rot_, 'fov': 52.0}, 320, 180, ss=1); i2, _, _ = F.render(sc_, {'pos': [1.0e6, 2.0e5, -7.0e5], 'rot': rot_, 'fov': 52.0}, 320, 180, ss=1)
p11 += [] if np.array_equal(i1, i2) and i1.max() > 0 else ['star field depends on position']
check('layersIndependentAndDefaults', not p11, problems=p11, ringPixels=Ly['LAY-giant-rings']['ringPixelsVsRingsOff'])
# 12 frozen packages untouched
pk = sorted({'/'.join(a['path'].split('/')[:a['path'].split('/').index('fbx')]) for l in LAY['layers'] for a in l['assets'] if '/fbx/' in a['path']} |
            {P0R, C.KIT + '/prep-p1', C.FLIGHT01, C.GA + 'ART-GP-005-fix-main159/staging', C.GA + 'ART-GP-006C-qinghe/staging-far', C.GA + 'ART-GP-006C-qinghe/staging-near-r2'})
fz = []
for rel_ in pk:
    d = os.path.join(ROOT, rel_); bad = [r for r, h in sums_of(d).items() if not os.path.isfile(os.path.join(d, r)) or C.sha(os.path.join(d, r)) != h]
    if bad:
        fz.append([rel_, bad[:3]])
check('frozenPackagesUntouched', not fz and len(pk) >= 10, problems=fz, packages=len(pk))
# 13 flags and modes
fl, cmf, mx = [], [], {}
for name, dd_ in (('layers-p1', LAY), ('materials-p1', MAT), ('transition-p1', TRN)):
    fl += ['%s.%s' % (name, k) for k in ('unrealVerified', 'gpuVerified', 'installed') if dd_.get(k) is not False]
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl += [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False] + [k for k in ('cpuOnly',) if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8')); cmf = [k for k, v in cm['modes'].items() if not v['ok']]; mx = cm.get('negativeExits', {})
neg_ok = (not (FROZEN or PACKAGE)) or (len(mx) >= 3 and all(v.get('exit') == 1 for v in mx.values()))
check('flagsAndModes', not fl and not cmf and neg_ok, flags=fl, checkerModesFailed=cmf, mutatedPackages=mx)
out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (raw FBX, PNG, json, numpy recomposition); no Unreal, no GPU', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    os.makedirs(os.path.join(KIT, 'reports'), exist_ok=True)
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)

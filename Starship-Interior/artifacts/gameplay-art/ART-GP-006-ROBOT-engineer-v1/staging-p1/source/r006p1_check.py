# ART-GP-006-ROBOT P1 checks (CPU, read only, no Blender). Exit 1 if any check fails, 2 if the report path is refused.
# Raw binary FBX in float64 (fbx_raw.py parser): three LOD FBX + the diagnostic clip FBX against the MAIN236 contract and the frozen P0-fold
# greybox FBX (same 21 bones, Lcl transforms and bind matrices), rigid one-bone weights, triangle budgets, two material slots, micro faces and
# coplanar overlaps (any orientation), one UV atlas (no overlap, inside its islands, lower LODs inside LOD0 islands, texel density), the
# texture set (size, encoding, unit normals, DirectX sign from the Blender bake calibration, per-paint roughness / metallic), the fold
# interface and wheel clock (contract formula, rate, stop / reverse, wheel angle = displacement / R, held through folding, no root motion),
# all-LOD all-frame envelopes against the greybox under the same frames, capsule distance diagnostic, joint clearances (parent / child
# included), E236-01 pseudo-vector axes against the measured endpoints, references by SHA-256, frozen packages untouched, negative tests,
# files and flags.
# Report policy (same as the earlier packages): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report must
# resolve outside the checked package and outside every frozen package, otherwise exit 2 and nothing is written.
# Usage: python r006p1_check.py <package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, json, hashlib, math, collections, copy
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, os.path.join(KIT, 'source'))
import numpy as np
from PIL import Image
import fbx_raw as FR
import p1_meshcheck as MC
import p1_tex as TX

PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside(path, base):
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


if REPORT:
    fa = frozen_ancestor(REPORT)
    if inside(REPORT, KIT) or fa:
        print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside(REPORT, KIT) else fa))
        sys.exit(2)
GA = 'Starship-Interior/artifacts/gameplay-art/'
ROBOT = GA + 'ART-GP-006-ROBOT-engineer-v1/'
FROZEN_PKGS = [ROBOT + 'staging-p0', ROBOT + 'staging-p0-fold', GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1', GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes',
               GA + 'ART-GP-006-NPC-engineer-v1/staging-p1-r3', GA + 'ART-GP-007-interceptor-visual-v1/staging-p2', GA + 'ART-GP-008-combat-feedback-v1/staging-p1',
               GA + 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4', GA + 'ART-UI-01-interface-rebuild-v1/staging-b3', GA + 'ART-UI-02-repair-crew-v1/staging-p2',
               GA + 'ART-UI-03-flight-guidance-proposal/staging-p0', GA + 'ART-UI-03-flight-guidance-v1/staging-p1', GA + 'ART-FUT-TRANSIT-01-concept-r2/staging']
GREY_FBX = os.path.join(ROOT, ROBOT + 'staging-p0-fold/fbx/SK_RobotA_Greybox.fbx')
CONTRACT = os.path.join(ROOT, 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-006-ROBOT-fold-main236.json')
LIMITS = {'triangles': [24000, 12000, 4500], 'materialSlots': 2, 'materials': ['M_RobotA_Shell', 'M_RobotA_Dark'], 'textureMaxPx': 2048, 'envelopeTolCm': 0.05,
          'foldTargetCm': 120.0, 'readyCm': 153.6, 'foldedCm': 119.1, 'heightStepCm': 2.5, 'lowestCm': -0.05, 'bindTol': 1e-4, 'axisTolCm': 0.002,
          'noSlipCmS': 0.05, 'wrongSignMinCmS': 10.0, 'clearanceMinCm': 0.1, 'motionTol': 1e-3, 'framesMin': 1400}
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:1200]))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(rel):
    return json.load(open(os.path.join(KIT, rel), encoding='utf-8'))


def nm(n):
    return n[1][1].split(b'\x00')[0].decode()


class Fbx:
    """the parts of a binary FBX these checks need (float64, nothing re-rounded)"""
    def __init__(self, path):
        self.top = FR.parse_fbx(path); self.objs = FR.find(self.top, 'Objects')[0][2]
        self.gs = FR.props70(FR.find(self.top, 'GlobalSettings')[0])
        self.models = {nm(m): m for m in FR.find(self.objs, 'Model')}; self.mid = {m[1][0]: n for n, m in self.models.items()}
        self.conns = [c[1] for c in FR.find(FR.find(self.top, 'Connections')[0][2], 'C')]
        self.limbs = sorted(n for n, m in self.models.items() if m[1][2].split(b'\x00')[0] == b'LimbNode')
        self.parent = {self.mid[c[1]]: self.mid[c[2]] for c in self.conns if c[0] == b'OO' and c[1] in self.mid and c[2] in self.mid}
        self.stacks = len(FR.find(self.objs, 'AnimationStack')); self.geoms = FR.find(self.objs, 'Geometry')

    def lcl(self, bone):
        p = FR.props70(self.models[bone])
        return [np.array(p.get(k, [0, 0, 0] if k != 'Lcl Scaling' else [1, 1, 1])[-3:], float) for k in ('Lcl Translation', 'Lcl Rotation', 'Lcl Scaling')]

    def bindpose(self):
        out = {}
        for pose in FR.find(self.objs, 'Pose'):
            for pn in FR.find(pose[2], 'PoseNode'):
                nid = FR.find(pn[2], 'Node')[0][1][0]; mat = FR.find(pn[2], 'Matrix')[0][1][0]
                if nid in self.mid:
                    out[self.mid[nid]] = np.array(mat, float).reshape(4, 4)
        return out

    def mesh(self, model):
        mid = self.models[model][1][0]; kids = {c[1] for c in self.conns if c[2] == mid}
        geo = [g for g in self.geoms if g[1][0] in kids][0]
        mats = [nm(m) for m in FR.find(self.objs, 'Material') if m[1][0] in kids]
        Vv = np.array(FR.find(geo[2], 'Vertices')[0][1][0], float).reshape(-1, 3); I = FR.find(geo[2], 'PolygonVertexIndex')[0][1][0]
        polys, cur = [], []
        for k in I:
            if k < 0:
                cur.append(-k - 1); polys.append(cur); cur = []
            else:
                cur.append(k)
        uvl = FR.find(geo[2], 'LayerElementUV'); uv = None
        if uvl:
            L = uvl[0]; vals = np.array(FR.find(L[2], 'UV')[0][1][0], float).reshape(-1, 2)
            idx = FR.find(L[2], 'UVIndex'); uv = vals[np.array(idx[0][1][0])] if idx else vals
        ml = FR.find(geo[2], 'LayerElementMaterial'); pm = np.zeros(len(polys), int)
        if ml:
            arr = FR.find(ml[0][2], 'Materials')[0][1][0]
            pm = np.array(arr if len(arr) == len(polys) else [arr[0]] * len(polys), int)
        clusters = {}
        for dfm in FR.find(self.objs, 'Deformer'):
            if dfm[1][2].split(b'\x00')[0] == b'Cluster':
                ix = FR.find(dfm[2], 'Indexes'); w = FR.find(dfm[2], 'Weights')
                clusters[dfm[1][0]] = (ix[0][1][0] if ix else [], w[0][1][0] if w else [])
        cb = {self.mid[c[1]]: v for c in self.conns if c[1] in self.mid and c[2] in clusters for v in [clusters[c[2]]]}
        return {'V': Vv, 'polys': polys, 'uv': uv, 'uvLayers': len(uvl), 'mats': mats, 'polyMat': pm, 'clusters': cb}


def tris_of(polys):
    T, C, o = [], [], 0
    for p in polys:
        T += [(p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1)]; C += [(o, o + i, o + i + 1) for i in range(1, len(p) - 1)]; o += len(p)
    return np.array(T, np.int64), np.array(C, np.int64)


CON = json.load(open(CONTRACT, encoding='utf-8')); BONES = CON['skeleton']['requiredBones']; CPAR = CON['skeleton']['parents']
RIG = load('reports/rig.json'); MAT = load('reports/materials.json'); UVJ = load('reports/uv.json')
ENV, CAPJ, JNT, SIG = load('reports/envelope.json'), load('reports/capsule.json'), load('reports/joints.json'), load('reports/rig-signed.json')
MOS, MCK, MOT = load('reports/motion-samples.json'), load('reports/motion-check.json'), load('reports/motion.json')
F = [Fbx(os.path.join(KIT, 'fbx', 'SK_RobotA_LOD%d.fbx' % l)) for l in range(3)]
D = Fbx(os.path.join(KIT, 'fbx', 'diagnostic', 'SK_RobotA_DemoClips.fbx')); GREY = Fbx(GREY_FBX)
MESH = [F[l].mesh('SK_RobotA_LOD%d' % l) for l in range(3)]
TRI = [tris_of(m['polys']) for m in MESH]


# 1 FBX units, skeleton names / parents, root, budgets, slots, no animation / collision in the LOD files
def fbx_problems(F, MESH, TRI):
    pr = []
    for l, (f, m, (T, _)) in enumerate(zip(F, MESH, TRI)):
        if f.gs.get('UnitScaleFactor', [None])[-1] != 1.0:
            pr.append([l, 'UnitScaleFactor'])
        if f.limbs != sorted(BONES):
            pr.append([l, 'bones', sorted(set(f.limbs) ^ set(BONES))])
        bad_par = [b for b in BONES if b in f.parent and CPAR[b] and f.parent.get(b) != CPAR[b]]
        if bad_par:
            pr.append([l, 'parents', bad_par])
        t_, r_, s_ = f.lcl('root') if 'root' in f.models else ([1], [1], [1])
        if np.abs(t_).max() > 1e-6 or np.abs(r_).max() > 1e-6 or np.abs(s_ - 1).max() > 1e-6:
            pr.append([l, 'root not identity'])
        if len(T) > LIMITS['triangles'][l]:
            pr.append([l, 'triangles', len(T)])
        if sorted(m['mats']) != sorted(LIMITS['materials']) or len(m['mats']) > LIMITS['materialSlots']:
            pr.append([l, 'materials', m['mats']])
        if f.stacks:
            pr.append([l, 'animation stacks in a LOD FBX', f.stacks])
        if any(n.startswith(('UCX_', 'UBX_', 'USP_', 'UCP_')) for n in f.models):
            pr.append([l, 'collision proxy'])
    if not len(TRI[0][0]) > len(TRI[1][0]) > len(TRI[2][0]):
        pr.append('LOD order')
    return pr


fp = fbx_problems(F, MESH, TRI)
if D.geoms or D.stacks < 6 or D.limbs != sorted(BONES):
    fp.append(['diagnostic clips FBX', len(D.geoms), D.stacks])
check('fbxSkeletonBudgetsSlots', not fp, triangles=[len(t[0]) for t in TRI], budgets=LIMITS['triangles'], materials=MESH[0]['mats'], diagnosticTakes=D.stacks, problems=fp)


# 2 bind identical to the frozen P0-fold greybox and to the MAIN236 native reference positions
def bind_problems(files, grey, tol):
    pr = []; gb = grey.bindpose()
    for name, f in files:
        bp = f.bindpose()
        for b in BONES:
            for a, g_, k in zip(f.lcl(b), grey.lcl(b), ('T', 'R', 'S')):
                if np.abs(a - g_).max() > tol:
                    pr.append([name, b, 'Lcl ' + k, round(float(np.abs(a - g_).max()), 6)])
            if b in bp and b in gb and np.abs(bp[b] - gb[b]).max() > tol:
                pr.append([name, b, 'bind matrix'])
            if name != 'diagnostic' and b not in bp:
                pr.append([name, b, 'no bind matrix'])
    for b in RIG['bones']:
        ref = CON['skeleton']['nativeReferenceWorld'][b['bone']]['t']
        if np.abs(np.array(b['pivotCm']) - np.array(ref)).max() > 1e-3:
            pr.append(['rig.json pivot vs MAIN236 nativeReferenceWorld', b['bone'], b['pivotCm'], ref])
    return pr


bp_ = bind_problems([('LOD%d' % l, F[l]) for l in range(3)] + [('diagnostic', D)], GREY, LIMITS['bindTol'])
check('bindEqualsFrozenGreybox', not bp_, bones=len(BONES), files=4, problems=bp_[:10])


# 3 rigid one-bone weights
def weight_problems(m):
    inf = collections.defaultdict(list)
    for bone, (idx, w) in m['clusters'].items():
        for i, x in zip(idx, w):
            if x > 1e-9:
                inf[i].append((bone, x))
    return [i for i in range(len(m['V'])) if len(inf.get(i, [])) != 1 or abs(inf[i][0][1] - 1.0) > 1e-6], inf


WP = [weight_problems(m) for m in MESH]
check('rigidSingleBoneWeights', not any(w[0] for w in WP), vertices=[len(m['V']) for m in MESH], badVertices=[w[0][:5] for w in WP])

# 4 micro faces and coplanar overlaps
mfc = {}
for l in range(3):
    T = TRI[l][0]; mfc['LOD%d' % l] = {'micro': MC.micro_faces(MESH[l]['V'], T), 'coplanar': len(MC.coplanar(MESH[l]['V'], T))}
check('microAndCoplanar', all(v['micro']['dropRule'] == 0 and v['micro']['below0.01mm2'] == 0 and v['coplanar'] == 0 for v in mfc.values()), lods=mfc,
      rule='native drop |(P1-P2)x(P0-P2)|^2 < 1e-8 (UE cm float32), faces >= 0.01 mm^2, no coplanar overlap > 1 mm^2 in any orientation')

# 5 UV atlas
RECTS = [tuple(e['rect']) for e in UVJ['islands']]


def uv_problems(l, rects):
    m = MESH[l]; T, C = TRI[l]; pr = {}
    if m['uv'] is None or m['uvLayers'] != 1:
        return {'uvLayers': m['uvLayers']}, None
    UVt = m['uv'][C]
    pr['outsideUnit'] = int(((UVt < -1e-9) | (UVt > 1 + 1e-9)).any(axis=(1, 2)).sum())
    S = UVJ['size']; c = UVt.mean(1) * S
    R = np.array([r[:4] for r in rects], float)
    memb = ((c[:, None, 0] >= R[None, :, 0] - 0.5) & (c[:, None, 0] <= R[None, :, 0] + R[None, :, 2] + 0.5) &
            (c[:, None, 1] >= R[None, :, 1] - 0.5) & (c[:, None, 1] <= R[None, :, 1] + R[None, :, 3] + 0.5))
    inr = memb.any(1); wt = np.array([e['weight'] for e in UVJ['islands']])[memb.argmax(1)]
    pr['centroidOutsideIslands'] = int((~inr).sum())
    stats, cov, _ = MC.uv_problems(UVt, np.zeros(len(UVt), int), {0: (0, 0, S, S, False)}, S)
    pr['overlapTexels'] = stats['overlapTexels']; pr['coveredTexels'] = stats['coveredTexels']
    P = m['V'][T]; a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    e1, e2 = UVt[:, 1] - UVt[:, 0], UVt[:, 2] - UVt[:, 0]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * S * S
    dens = np.sqrt(a2 / np.maximum(a3, 1e-12))

    def pct(sel):
        d_, a_ = dens[sel], a3[sel]; o = np.argsort(d_); cw = np.cumsum(a_[o]) / a_.sum()
        return {'p10Area': round(float(d_[o][np.searchsorted(cw, 0.1)]), 3), 'medianArea': round(float(d_[o][np.searchsorted(cw, 0.5)]), 3),
                'p90Area': round(float(d_[o][np.searchsorted(cw, 0.9)]), 3)}
    pr['texelPerCm'] = pct(np.ones(len(dens), bool)); pr['texelPerCmVisible'] = pct(wt >= 0.6)
    pr['visibleNote'] = 'islands with design weight >= 0.6; hidden faces (bottoms, shaft walls, tyre beads, caps inside parts) are packed at 0.1-0.35'
    return pr, cov


def rect_problems(rects, S, pad):
    pr = []
    for i, a in enumerate(rects):
        if a[0] < 0 or a[1] < 0 or a[0] + a[2] > S or a[1] + a[3] > S:
            pr.append(['outside atlas', i])
        for j in range(i + 1, len(rects)):
            b = rects[j]
            if a[0] < b[0] + b[2] + 2 * pad - 1 and b[0] < a[0] + a[2] + 2 * pad - 1 and a[1] < b[1] + b[3] + 2 * pad - 1 and b[1] < a[1] + a[3] + 2 * pad - 1:
                pr.append(['gutter < 2 x %d px' % pad, i, j])
    return pr


UVP = {}; uvbad = []
for l in range(3):
    pr, _ = uv_problems(l, RECTS); UVP['LOD%d' % l] = pr
    if pr.get('outsideUnit') or pr.get('centroidOutsideIslands') or pr.get('overlapTexels') or 'uvLayers' in pr:
        uvbad.append(l)
rp_ = rect_problems(RECTS, UVJ['size'], UVJ['paddingPx'])
if UVP['LOD0']['texelPerCmVisible']['p10Area'] < 3.0:
    uvbad.append('density')
check('uvAtlasAllLods', not uvbad and not rp_, islands=len(RECTS), lods=UVP, rectProblems=rp_[:5])

# 6 texture set
TEXF = {k: os.path.join(KIT, v['path']) for k, v in MAT['textures'].items()}
tp, tinfo = [], {}
IMG = {}
for k, p in TEXF.items():
    if not os.path.isfile(p):
        tp.append([k, 'missing']); continue
    im = Image.open(p); tinfo[k] = [im.width, im.height, im.mode]
    if im.width > LIMITS['textureMaxPx'] or im.height > LIMITS['textureMaxPx'] or im.mode != 'RGB' or im.width != UVJ['size']:
        tp.append([k, 'size / mode', im.size, im.mode])
    IMG[k] = np.asarray(im.convert('RGB'), np.float32)[::-1] / 255.0      # Y up like the atlas
    if os.path.isabs(MAT['textures'][k]['path']) or '..' in MAT['textures'][k]['path']:
        tp.append([k, 'path not package-relative'])
if 'Normal' in IMG:
    n = IMG['Normal'] * 2 - 1; ln = np.linalg.norm(n, axis=-1)
    if np.mean(np.abs(ln - 1) < 0.03) < 0.999 or (n[..., 2] <= 0).any():
        tp.append(['normal vectors', float(np.mean(np.abs(ln - 1) < 0.03))])
CAL = load('reports/normal-calibration.json'); bl = np.array(CAL['blender_opengl']); gd = np.array(CAL['generator_directx'])
N_ = bl.shape[0]; Xc, Yc = np.meshgrid(-5 + 10 * (np.arange(N_) + 0.5) / N_, -5 + 10 * (np.arange(N_) + 0.5) / N_)
regen = TX.height_to_normal_dx(TX.dome(Xc, Yc, 0.6, -0.4, 3.0, 0.6), N_ / 10.0) * 0.5 + 0.5
cr = float(np.corrcoef(bl[..., 0].ravel(), gd[..., 0].ravel())[0, 1]); cg = float(np.corrcoef(bl[..., 1].ravel(), gd[..., 1].ravel())[0, 1])
if not (cr > 0.99 and cg < -0.99 and np.abs(regen - gd).max() < 1e-3):
    tp.append(['DirectX calibration', round(cr, 4), round(cg, 4)])
PM = {}
METAL = {'steel', 'steel_polished', 'alloy'}
if 'ORM' in IMG:
    acc = collections.defaultdict(lambda: [0.0, 0.0, 0])
    for e in UVJ['islands']:
        x0, y0, w, h, _ = e['rect']; blk = IMG['ORM'][y0:y0 + h, x0:x0 + w]
        a = acc[e['paint']]; a[0] += float(blk[..., 1].sum()); a[1] += float(blk[..., 2].sum()); a[2] += blk[..., 1].size
    for pn, (r, mt, c) in acc.items():
        PM[pn] = {'roughness': round(r / c, 3), 'metallic': round(mt / c, 3)}
        pal = UVJ['palette'][pn]
        if abs(PM[pn]['roughness'] - pal['roughness']) > 0.12 or (pn in METAL and PM[pn]['metallic'] < 0.85) or (pn not in METAL and PM[pn]['metallic'] > 0.15):
            tp.append(['paint', pn, PM[pn]])
check('textureSet', not tp, files=tinfo, normalCalibration={'R': round(cr, 4), 'G': round(cg, 4)}, paints=PM, problems=tp)


# 7 fold interface and wheel clock against the contract
def s_(x):
    c = min(1.0, max(0.0, x)); return c * c * (3 - 2 * c)


def motion_problems(mos, mck, mot, R):
    pr = []
    fd = mot['fold']
    if fd['mast_1']['cm'] != '-34.5 * s((F - 0.15) / 0.70)' or fd['steer']['authoringDeg'] != {'fl': 45.0, 'fr': -45.0, 'bl': -45.0, 'br': 45.0} or fd['rateS'] != 0.5:
        pr.append('motion.json fold mapping differs from MAIN236')
    for an, e in mck['actions'].items():
        if max(e['mast_1'], e['steer'], e['scan'], e['wheel'], e['unchanged']) > LIMITS['motionTol'] or e['rootMotionCm'] > 1e-6 or e['rootDeg'] > 1e-6:
            pr.append([an, 'keyed action vs contract', e])
    for an, rows in mos.items():
        if an in ('A_work',):
            continue
        th0 = rows[0]['wheelDeg'] - math.degrees(rows[0]['sCm'] / R)
        for i, r in enumerate(rows):                                      # relative 1e-5: R is published to 4 decimals (12.1951)
            exp = math.degrees((r['sCm'] - rows[0]['sCm']) / R)
            if abs((r['wheelDeg'] - rows[0]['wheelDeg']) - exp) > 1e-5 * abs(exp) + 1e-6:
                pr.append([an, i, 'wheel angle != displacement / R']); break
        for i in range(1, len(rows)):
            a, b = rows[i - 1], rows[i]
            if b['sCm'] < a['sCm'] - 1e-9:
                pr.append([an, i, 'displacement runs backwards']); break
            if abs(b['sCm'] - a['sCm']) < 1e-12 and abs(b['wheelDeg'] - a['wheelDeg']) > 1e-9:
                pr.append([an, i, 'wheel spins while not moving']); break
            if (a['F'] > 1e-9 or b['F'] > 1e-9) and abs(b['wheelDeg'] - a['wheelDeg']) > 1e-9:
                pr.append([an, i, 'wheel phase changes while folding / parked']); break
            if abs(b['F'] - a['F']) > 0.5 / 30 + 1e-9:
                pr.append([an, i, 'F faster than 0.5 / s']); break
    ia = [r['F'] for r in mos['A_fold_interrupt']]; d = np.diff(ia)
    sg = np.sign(np.round(d, 9)); nz = sg[sg != 0]
    if not ((d == 0).any() and (np.diff(nz) != 0).sum() >= 3):
        pr.append('interrupt clip lacks stop + reverse')
    return pr


R_ = RIG['drive']['wheelRadiusCm']; mp_ = motion_problems(MOS, MCK, MOT, R_)
if abs(R_ - CON['motion']['wheelRadiusCm']) > 1e-4 or abs(RIG['drive']['refSpeedCmS'] - CON['motion']['speedCmS']) > 1e-6:
    mp_.append(['drive constants', R_, CON['motion']['wheelRadiusCm']])
check('foldInterfaceAndWheelClock', not mp_, actions=sorted(MOS), keyedVsContract=MCK['actions'], problems=mp_[:8])


# 8 envelopes (all LODs, all frames) against the greybox under the same frames; fbx meshes = measured meshes; greybox ref = frozen FBX
def rest_hash(V):
    rv = np.round(V.astype(np.float32).astype(np.float64), 3) + 0.0; rv = rv[np.lexsort(rv.T[::-1])]
    return hashlib.sha256(rv.tobytes()).hexdigest()


def env_problems(env):
    pr = []; G = env['objects']['SK_RobotA_GreyRef']['states']; tol = LIMITS['envelopeTolCm']
    for l in range(3):
        S_ = env['objects']['SK_RobotA_LOD%d' % l]['states']
        for st, s in S_.items():
            for k in ('maxRadialCm', 'maxWidthCm', 'maxDepthCm', 'maxHeightCm'):
                if s[k] > G[st][k] + tol:
                    pr.append(['LOD%d' % l, st, k, s[k], G[st][k]])
            if s['lowestCm'] < LIMITS['lowestCm']:
                pr.append(['LOD%d' % l, st, 'lowest', s['lowestCm']])
        if S_['parked_folded']['maxHeightCm'] > LIMITS['foldTargetCm'] or abs(S_['parked_folded']['maxHeightCm'] - LIMITS['foldedCm']) > tol \
                or abs(S_['ready_idle']['maxHeightCm'] - LIMITS['readyCm']) > tol:
            pr.append(['LOD%d' % l, 'ready / folded heights', S_['ready_idle']['maxHeightCm'], S_['parked_folded']['maxHeightCm']])
        for an, ser in env['objects']['SK_RobotA_LOD%d' % l]['series'].items():
            if an != 'A_work' and len(ser) > 1 and max(abs(ser[i + 1][1] - ser[i][1]) for i in range(len(ser) - 1)) > LIMITS['heightStepCm']:
                pr.append(['LOD%d' % l, an, 'height jump'])
    return pr


ep = env_problems(ENV)
for l in range(3):
    if rest_hash(MESH[l]['V']) != ENV['objects']['SK_RobotA_LOD%d' % l]['restVertexHash'] or ENV['objects']['SK_RobotA_LOD%d' % l]['triangles'] != len(TRI[l][0]):
        ep.append(['LOD%d measured mesh != delivered FBX' % l])
if rest_hash(GREY.mesh('SK_RobotA_Greybox')['V']) != ENV['objects']['SK_RobotA_GreyRef']['restVertexHash']:
    ep.append('greybox reference != frozen P0-fold FBX')
for o in ENV['objects'].values():
    if o['rigidVsBlenderMaxErrCm'] > 1e-3:
        ep.append(['rigid vs Blender', o['rigidVsBlenderMaxErrCm']])
check('envelopesAllLodsAllFrames', not ep, states={o.replace('SK_RobotA_', ''): {s: [v['maxHeightCm'], v['maxRadialCm']] for s, v in ENV['objects'][o]['states'].items()}
                                                   for o in ENV['objects']}, tolCm=LIMITS['envelopeTolCm'], problems=ep[:8])


# 9 capsule distance diagnostic
def capsule_problems(capj, V_by_lod, readme):
    pr = []
    for l, V in enumerate(V_by_lod):
        z = np.clip(V[:, 2], 32.0, 146.0); dd = np.sqrt(V[:, 0] ** 2 + V[:, 1] ** 2 + (V[:, 2] - z) ** 2) - 32.0; o = dd > 1e-3
        reg = np.where(V[:, 2] < 32.0, 0, np.where(V[:, 2] > 146.0, 2, 1)); bp = capj['objects']['SK_RobotA_LOD%d' % l]['bindPose']
        if int(o.sum()) != bp['outsideVertices'] or int((o & (reg > 0)).sum()) or bp['sideVertices'] or bp['upperCapVertices']:
            pr.append(['LOD%d' % l, 'bind recount', int(o.sum()), bp['outsideVertices']])
        for an, a in capj['objects']['SK_RobotA_LOD%d' % l]['actions'].items():
            if an != 'A_work' and (a['sideMaxVertices'] or a['upperCapMaxVertices']):
                pr.append(['LOD%d' % l, an, 'outside the side band / upper cap'])
    if '不是完整胶囊包含' not in readme:
        pr.append('README lacks the non-containment statement')
    return pr


README = open(os.path.join(KIT, 'README.md'), encoding='utf-8').read() if os.path.isfile(os.path.join(KIT, 'README.md')) else ''
cp = capsule_problems(CAPJ, [m['V'] for m in MESH], README)
check('capsuleDiagnostic', not cp, bind={l: CAPJ['objects'][l]['bindPose'] for l in CAPJ['objects']}, problems=cp)

# 10 joint clearances (every LOD, every frame, parent / child included)
HOUSING = ('slew_ring_', 'fork_crown_', 'collar', 'fork_plate_', 'axle_boss_', 'axle_', 'drawer_front_', 'arm_boss', 'shoulder_hub', 'mast_band', 'mast_wiper',
           'mast_stage2', 'pan_collar', 'yoke_plate_', 'tilt_axle', 'upper_link', 'elbow_hub', 'fore_link', 'wrist_', 'deck', 'trunk_body')


def joint_problems(jnt):
    pr = []
    for o, j in jnt['objects'].items():
        if not j['pass'] or j['framesChecked'] < LIMITS['framesMin']:
            pr.append([o, 'intersections', list(j['intersections'])[:4], j['framesChecked']])
        for h in j['bindContacts']:
            if not h[4] or not (h[0].startswith(HOUSING) and h[1].startswith(HOUSING)):
                pr.append([o, 'bind contact not a parent / child housing', h[:2]])
        if j['clearanceSmallest'] and j['clearanceSmallest'][0]['cm'] < LIMITS['clearanceMinCm']:
            pr.append([o, 'clearance', j['clearanceSmallest'][0]])
    return pr


jp = joint_problems(JNT)
check('jointClearancesAllLods', not jp, frames={o: j['framesChecked'] for o, j in JNT['objects'].items()},
      smallest={o: j['clearanceSmallest'][0] for o, j in JNT['objects'].items()}, housings=len(JNT['objects']['SK_RobotA_LOD0']['bindContacts']), problems=jp[:6])


# 11 E236-01: pseudo-vector axes in rig.json reproduce the measured endpoints; wheels no-slip with a wrong-sign counter-example
def rot_about(p, c, axis, deg):
    k = np.array(axis, float); k /= np.linalg.norm(k); v = np.array(p, float) - np.array(c, float); t = math.radians(deg)
    return np.array(c) + v * math.cos(t) + np.cross(k, v) * math.sin(t) + k * (k @ v) * (1 - math.cos(t))


EXPECT = {b: [0.0, 1.0, 0.0] for b in ('wheel_fl', 'wheel_fr', 'wheel_bl', 'wheel_br', 'sensor_tilt', 'arm_upper', 'arm_fore', 'arm_tool')}
EXPECT.update({b: [0.0, 0.0, -1.0] for b in ('root', 'steer_fl', 'steer_fr', 'steer_bl', 'steer_br', 'sensor_pan')})


def axis_problems(rig, sig):
    pr = []; ax = {b['bone']: b.get('axisUEPseudoVector') for b in rig['bones']}
    for b, e in EXPECT.items():
        if ax.get(b) is None or np.abs(np.array(ax[b]) - np.array(e)).max() > 1e-9:
            pr.append([b, 'axisUEPseudoVector', ax.get(b), e])
    for j in sig['joints']:
        if j['joint'] == 'rot':
            t = j['test']; got = rot_about(t['pointUE_at0'], j['pivotUE'], ax[j['bone']], t['valueDeg'])
            if np.linalg.norm(got - np.array(t['pointUE_atPlus'])) > LIMITS['axisTolCm']:
                pr.append([j['bone'], 'axis does not reproduce the measured endpoint', round(float(np.linalg.norm(got - np.array(t['pointUE_atPlus']))), 4)])
    for t in sig['wheelTests']:
        if t['maxResidualCmS'] > LIMITS['noSlipCmS'] or t['minWrongSignResidualCmS'] < LIMITS['wrongSignMinCmS']:
            pr.append([t['case'], t['maxResidualCmS'], t['minWrongSignResidualCmS']])
    return pr


ap = axis_problems(RIG, SIG)
check('e236PseudoVectorAxes', not ap, plusY=sorted(b for b, e in EXPECT.items() if e[1] == 1.0), wheelCases=len(SIG['wheelTests']), problems=ap[:8])

# 12 referenced sources by SHA-256
reuse = load('source/r006p1_reuse.json')
rf = [r['path'] for r in reuse['files'] if not os.path.isfile(os.path.join(ROOT, r['path'])) or sha(os.path.join(ROOT, r['path'])) != r['sha256']]
check('referencesBySha', not rf, files=len(reuse['files']), mismatches=rf)

# 13 frozen packages untouched
fz, counted = [], {}
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); s = os.path.join(d, 'SHA256SUMS.txt')
    if not os.path.isfile(s):
        fz.append([p, 'no SHA256SUMS.txt']); continue
    listed = {}
    for ln in open(s, encoding='utf-8-sig').read().splitlines():
        if ln.strip():
            h, f_ = ln.split(None, 1); listed[f_.strip().lstrip('*').replace('\\', '/')] = h
    actual = {os.path.relpath(os.path.join(a, f_), d).replace('\\', '/') for a, _, fs in os.walk(d) for f_ in fs} - {'SHA256SUMS.txt'}
    badf = [f_ for f_, h in listed.items() if not os.path.isfile(os.path.join(d, f_)) or sha(os.path.join(d, f_)) != h]
    counted[p.split('/', 3)[-1]] = len(listed)
    if badf or actual - set(listed):
        fz.append([p, badf[:3], sorted(actual - set(listed))[:3]])
check('frozenPackagesUntouched', not fz, packages=len(counted), problems=fz)

# 14 negative tests (in memory)
NEG = {}
r2 = copy.deepcopy(RIG)
for b in r2['bones']:
    if b['bone'] in EXPECT and EXPECT[b['bone']][1] == 1.0:
        b['axisUEPseudoVector'] = [0.0, -1.0, 0.0]
NEG['e236MinusY'] = len(axis_problems(r2, SIG)) >= 8
V0 = MESH[0]['V']; T0 = TRI[0][0]
NEG['degenerateFace'] = MC.micro_faces(np.vstack([V0, [[0, 0, 0], [1e-5, 0, 0], [0, 1e-5, 0]]]), np.vstack([T0, [[len(V0), len(V0) + 1, len(V0) + 2]]]))['dropRule'] > 0
n_ = len(V0); V3 = np.vstack([V0, [[300, 300, 50], [310, 300, 50], [300, 310, 50], [302, 302, 50], [312, 302, 50], [302, 312, 50]]])
NEG['coplanarOverlap'] = len(MC.coplanar(V3, np.vstack([T0, [[n_, n_ + 1, n_ + 2], [n_ + 3, n_ + 5, n_ + 4]]]))) > 0
m2 = dict(MESH[0]); cl = {k: (list(v[0]), list(v[1])) for k, v in m2['clusters'].items()}; kb = next(k for k, v in cl.items() if v[1]); cl[kb][1][0] = 0.5; m2['clusters'] = cl
NEG['splitWeight'] = len(weight_problems(m2)[0]) > 0
uvt = MESH[1]['uv'][TRI[1][1]][:2].copy(); uvt[1] = uvt[0]
NEG['uvOverlap'] = MC.uv_problems(uvt, np.zeros(2, int), {0: (0, 0, UVJ['size'], UVJ['size'], False)}, UVJ['size'])[0]['overlapTexels'] > 0
NEG['gutterTooSmall'] = len(rect_problems([(10, 10, 50, 50, False), (66, 10, 50, 50, False)], UVJ['size'], UVJ['paddingPx'])) > 0
e2 = copy.deepcopy(ENV); e2['objects']['SK_RobotA_LOD1']['states']['moving']['maxRadialCm'] += 0.3
NEG['envelopeWider'] = len(env_problems(e2)) > 0
mo2 = copy.deepcopy(MOS); r_ = mo2['A_P1_sequence']; k_ = next(i for i in range(1, len(r_)) if r_[i]['phase'] == 'wait'); r_[k_]['wheelDeg'] += 5.0
NEG['wheelIdleSpin'] = len(motion_problems(mo2, MCK, MOT, R_)) > 0
mot2 = copy.deepcopy(MOT); mot2['fold']['mast_1']['cm'] = '-30.0 * s((F - 0.15) / 0.70)'
NEG['foldFormulaChanged'] = len(motion_problems(MOS, MCK, mot2, R_)) > 0
class Shift:
    def __init__(s, f): s.f = f
    def lcl(s, b):
        t = s.f.lcl(b); return [t[0] + (np.array([0.5, 0, 0]) if b == 'mast_1' else 0), t[1], t[2]]
    def bindpose(s): return s.f.bindpose()
NEG['bindMoved'] = len(bind_problems([('LOD0', Shift(F[0]))], GREY, LIMITS['bindTol'])) > 0
j2 = copy.deepcopy(JNT); j2['objects']['SK_RobotA_LOD2']['pass'] = False; j2['objects']['SK_RobotA_LOD2']['intersections'] = {'a | b': {}}
NEG['intersection'] = len(joint_problems(j2)) > 0
NEG['containmentClaim'] = len(capsule_problems(CAPJ, [m['V'] for m in MESH], README.replace('不是完整胶囊包含', ''))) > 0
check('negativeTests', all(NEG.values()), caught=NEG)

# 15 files and flags
need = ['README.md', 'fbx/SK_RobotA_LOD0.fbx', 'fbx/SK_RobotA_LOD1.fbx', 'fbx/SK_RobotA_LOD2.fbx', 'fbx/diagnostic/SK_RobotA_DemoClips.fbx',
        'textures/T_RobotA_BaseColor.png', 'textures/T_RobotA_Normal.png', 'textures/T_RobotA_ORM.png', 'source/Robot_P1_source.blend'] + \
       ['source/' + f_ for f_ in ('p1_geo.py', 'p1_tex.py', 'p1_meshcheck.py', 'fbx_raw.py', 'r006p1_model.py', 'r006p1_export.py', 'r006p1_measure.py', 'r006p1_bake.py',
                                  'r006p1_textures.py', 'r006p1_render.py', 'r006p1_boards.py', 'r006p1_check.py', 'package_r006p1.py', 'r006p1_reuse.json')] + \
       ['reports/' + f_ for f_ in ('rig.json', 'rig-signed.json', 'motion.json', 'motion-samples.json', 'motion-check.json', 'materials.json', 'uv.json', 'parts.json',
                                   'envelope.json', 'capsule.json', 'joints.json', 'texture-stats.json', 'normal-calibration.json')] + \
       ['previews/P1-%d-%s.png' % (k, s) for k, s in ((1, 'robot-overview'), (2, 'lod-comparison'), (3, 'fold-stop-reverse'), (4, 'motion-wheels'), (5, 'materials-uv'),
                                                       (6, 'envelope-clearance'))] + (['manifest.json', 'reports/check-modes.json'] if PACKAGE or FROZEN else [])
mis = [f_ for f_ in need if not os.path.isfile(os.path.join(KIT, f_))]
blend1 = [f_ for a, _, fs in os.walk(KIT) for f_ in fs if f_.endswith('.blend1')]
fl, cm = [], []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m_ = load('manifest.json'); fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m_.get(k) is not False]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in load('reports/check-modes.json')['modes'].items() if not v['ok']]
check('filesAndFlags', not mis and not blend1 and not fl and not cm, missing=mis, blend1=blend1, flags=fl, checkerModesFailed=cm)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)

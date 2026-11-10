# ART-K01-01 top fore T1 (Claude, MAIN419 backup): the actual UV footprint of the candidate island on the reused 2K page. numpy + PIL, CPU only,
# no new image. The UV0 of the 700 triangles is read from the candidate FBX itself (not from the build's numbers). The island is covered with
# points (a sub-pixel grid inside every triangle, every vertex, every edge), and at the base level and at box mips 1..6 the report gives
#   - the texels that hold a point of the island, and the texels bilinear filtering reads for those points;
#   - the values of those texels and the bilinear value at every point: BaseColor, AO, roughness, metallic ranges;
#   - how many texels / points leave the role tolerance (palette spill), without softening it.
# Box mips: BaseColor is averaged in linear light (an sRGB texture), ORM is averaged as stored. This is arithmetic on the PNG pages: it is NOT a
# test of Unreal's cooked mips, block compression or anisotropic filtering.
# Usage: python k8_uvfoot.py <游戏 root> <dir with fbx/ and data/> [--no-write]
import sys, os, json, hashlib
import numpy as np
from PIL import Image
G, OUT = sys.argv[1:3]; WRITE = '--no-write' not in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
PR = json.load(open(os.path.join(SRC, 'k8_params.json'), encoding='utf-8')); PID = PR['part']; PG = PR['page']; S = PG['size']; FP = PR['footprint']; SUB = FP['subSamplesPerPx']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); cand = k1_fbx.batch_models(FBXP)[PID]; FM = json.load(open(os.path.join(OUT, 'data', 'face-map.json'), encoding='utf-8'))
CON = json.load(open(gp(PR['contract']['path']), encoding='utf-8')); E = CON['material']['uv0']['usablePixelEdges']; CR = PG['cleanRectPx']
BF = np.array([r[1] for r in FM['faces']], np.int64); assert BF.tolist() == CON['sourceScope']['baseTriangleIds'] and (cand['mat'][BF] == CON['material']['targetSlotIndex']).all()
UV = cand['UV']['UVMap'][cand['starts'][BF][:, None] + np.arange(3)[None, :]]; T = np.stack([UV[..., 0] * S, (1.0 - UV[..., 1]) * S], -1)       # page pixels: x right, y down from the top
assert sha(gp(PG['bc'])) == PG['bcSha256'] and sha(gp(PG['orm'])) == PG['ormSha256']
BC8 = np.asarray(Image.open(gp(PG['bc'])).convert('RGB')).astype(np.float64); ORM = np.asarray(Image.open(gp(PG['orm'])).convert('RGB')).astype(np.float64); assert BC8.shape == ORM.shape == (S, S, 3)
# ---------------------------------------------------------------- points that cover the island
x0, y0 = np.floor(T[..., 0].min()), np.floor(T[..., 1].min()); x1, y1 = np.ceil(T[..., 0].max()), np.ceil(T[..., 1].max())
gx = x0 + (np.arange(int((x1 - x0) * SUB)) + 0.5) / SUB; gy = y0 + (np.arange(int((y1 - y0) * SUB)) + 0.5) / SUB; inside = np.zeros((len(gy), len(gx)), bool); area = 0.0
for t in T:
    a, b, c = t; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]); area += abs(d) / 2
    if abs(d) < 1e-12: continue
    i0, i1 = np.searchsorted(gx, t[:, 0].min()), np.searchsorted(gx, t[:, 0].max()); j0, j1 = np.searchsorted(gy, t[:, 1].min()), np.searchsorted(gy, t[:, 1].max())
    if i1 <= i0 or j1 <= j0: continue
    X, Y = np.meshgrid(gx[i0:i1], gy[j0:j1]); w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d
    inside[j0:j1, i0:i1] |= (w1 >= -1e-9) & (w2 >= -1e-9) & (w1 + w2 <= 1 + 1e-9)
jj, ii = np.nonzero(inside); grid = np.stack([gx[ii], gy[jj]], 1); verts = np.unique(T.reshape(-1, 2), axis=0); edges = []
for t in T:
    for k in range(3):
        p, q = t[k], t[(k + 1) % 3]; n = max(2, int(np.ceil(np.linalg.norm(q - p) * SUB)) + 1); edges.append(p[None, :] + (q - p)[None, :] * np.linspace(0, 1, n)[:, None])
edges = np.concatenate(edges); PTS = np.concatenate([grid, verts, edges])
box = [float(PTS[:, 0].min()), float(PTS[:, 1].min()), float(PTS[:, 0].max()), float(PTS[:, 1].max())]
inside_contract = bool(box[0] > E['x'][0] and box[2] < E['x'][1] and box[1] > E['y'][0] and box[3] < E['y'][1])
# ---------------------------------------------------------------- box mips and sampling
def to_lin(c): c = c / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def to_srgb8(l): return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.maximum(l, 0) ** (1 / 2.4) - 0.055) * 255.0
def half(a): return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4.0
ROLE = np.array(PG['role']['bc'], float); RR = PG['role']['rough']; TOL = PG['tolerance']; lin = to_lin(BC8); orm = ORM.copy(); LEV = []
def rng(a): return [round(float(a.min()), 2), round(float(a.max()), 2)]
def bad(bc8, o): return (np.abs(bc8 - ROLE).max(-1) > TOL['baseColour']) | (o[..., 0] < TOL['aoMin']) | (np.abs(o[..., 1] - RR) > TOL['rough']) | (o[..., 2] > 0.5)
for L in range(max(FP['mips']) + 1):
    if L > 0: lin = half(lin); orm = half(orm)
    if L not in FP['mips']: continue
    n = S >> L; p = PTS / float(1 << L); bc8 = to_srgb8(lin)
    pi = np.clip(np.floor(p).astype(np.int64), 0, n - 1); point = np.unique(pi, axis=0)                               # texels that hold a point
    f = p - 0.5; i0 = np.floor(f).astype(np.int64); w = f - i0; ia = np.clip(i0, 0, n - 1); ib = np.clip(i0 + 1, 0, n - 1)   # bilinear, clamped at the page edge
    def bil(img): return (img[ia[:, 1], ia[:, 0]] * ((1 - w[:, 0]) * (1 - w[:, 1]))[:, None] + img[ia[:, 1], ib[:, 0]] * (w[:, 0] * (1 - w[:, 1]))[:, None]
                          + img[ib[:, 1], ia[:, 0]] * ((1 - w[:, 0]) * w[:, 1])[:, None] + img[ib[:, 1], ib[:, 0]] * (w[:, 0] * w[:, 1])[:, None])
    sbc = to_srgb8(bil(lin)); so = bil(orm); read = np.unique(np.concatenate([np.stack([ia[:, 0], ia[:, 1]], 1), np.stack([ib[:, 0], ia[:, 1]], 1), np.stack([ia[:, 0], ib[:, 1]], 1), np.stack([ib[:, 0], ib[:, 1]], 1)]), axis=0)
    tb = bc8[read[:, 1], read[:, 0]]; to_ = orm[read[:, 1], read[:, 0]]; pb = bc8[point[:, 1], point[:, 0]]; po = orm[point[:, 1], point[:, 0]]
    cr0, cr1 = (np.array([CR['x'], CR['y']]) / float(1 << L)), (np.array([CR['x'] + CR['w'], CR['y'] + CR['h']]) / float(1 << L))
    outside = int(((read[:, 0] < np.floor(cr0[0] + 1e-9)) | (read[:, 0] + 1 > np.ceil(cr1[0] - 1e-9)) | (read[:, 1] < np.floor(cr0[1] + 1e-9)) | (read[:, 1] + 1 > np.ceil(cr1[1] - 1e-9))).sum()) if L == 0 else \
        int(((read[:, 0] * (1 << L) < CR['x']) | ((read[:, 0] + 1) * (1 << L) > CR['x'] + CR['w']) | (read[:, 1] * (1 << L) < CR['y']) | ((read[:, 1] + 1) * (1 << L) > CR['y'] + CR['h'])).sum())
    LEV.append({'mip': L, 'texelPagePx': 1 << L, 'pageSize': n, 'texelsHoldingAPoint': int(len(point)), 'texelsReadByBilinear': int(len(read)), 'readTexelsReachingOutsideCleanRectangle': outside,
                'valuesAtPoints': {'baseColour': {'min': [round(float(x), 2) for x in sbc.min(0)], 'max': [round(float(x), 2) for x in sbc.max(0)]}, 'ao': rng(so[:, 0]), 'rough': rng(so[:, 1]), 'metal': rng(so[:, 2])},
                'valuesOfReadTexels': {'baseColour': {'min': [round(float(x), 2) for x in tb.min(0)], 'max': [round(float(x), 2) for x in tb.max(0)]}, 'ao': rng(to_[:, 0]), 'rough': rng(to_[:, 1]), 'metal': rng(to_[:, 2])},
                'spill': {'pointsOutOfTolerance': int(bad(sbc, so).sum()), 'points': int(len(PTS)), 'readTexelsOutOfTolerance': int(bad(tb, to_).sum()), 'holdingTexelsOutOfTolerance': int(bad(pb, po).sum()),
                          'maxBaseColourDiffAtPoints': round(float(np.abs(sbc - ROLE).max()), 2), 'minAoAtPoints': round(float(so[:, 0].min()), 2), 'maxRoughDiffAtPoints': round(float(np.abs(so[:, 1] - RR).max()), 2)}})
clean = [l['mip'] for l in LEV if l['spill']['pointsOutOfTolerance'] == 0]; spilled = [l['mip'] for l in LEV if l['spill']['pointsOutOfTolerance'] > 0]
texclean = [l['mip'] for l in LEV if l['spill']['readTexelsOutOfTolerance'] == 0]
R = {'task': PR['task'] + ' - backup: actual UV footprint', 'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(FBXP)}, 'contract': PR['contract'],
     'page': {'bc': PG['bc'], 'bcSha256': PG['bcSha256'], 'orm': PG['orm'], 'ormSha256': PG['ormSha256'], 'size': S, 'role': PG['role'], 'tolerance': TOL, 'cleanRectPx': CR},
     'method': {'uvSource': 'UV0 of the 700 contract triangles decoded from the candidate FBX', 'points': 'a %d x %d per pixel grid inside the triangles, every vertex and every edge' % (SUB, SUB),
                'mips': 'box filter by 2; BaseColor averaged in linear light and reported as sRGB 0..255, ORM averaged as stored; bilinear filtering with clamped addressing', 'rule': FP['rule']},
     'island': {'pagePixelBox': [round(x, 3) for x in box], 'areaPx2': round(area, 2), 'contractPixelEdges': E, 'whollyInsideContractEdges': inside_contract,
                'distanceToCleanRectangleEdgesPx': {'left': round(box[0] - CR['x'], 3), 'right': round(CR['x'] + CR['w'] - box[2], 3), 'top': round(box[1] - CR['y'], 3), 'bottom': round(CR['y'] + CR['h'] - box[3], 3)},
                'points': {'grid': int(len(grid)), 'vertices': int(len(verts)), 'edges': int(len(edges))}},
     'levels': LEV,
     'result': {'mipsWithEveryPointInsideTolerance': clean, 'mipsWithPointsOutOfTolerance': spilled, 'mipsWithEveryReadTexelInsideTolerance': texclean,
                'statement': 'tolerance = BaseColor within %d of %s, AO >= %d, roughness within %d of %d, metallic 0 (all of 255)' % (TOL['baseColour'], PG['role']['bc'], TOL['aoMin'], TOL['rough'], RR)},
     'notProved': 'Box-filter arithmetic on the PNG pages. Not a test of Unreal cooked mips, block compression, texture streaming or anisotropic filtering; engineering captures decide.'}
assert inside_contract, 'the island leaves the contract edges'
if WRITE: json.dump(R, open(os.path.join(OUT, 'data', 'uv-footprint.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K8_UVFOOT', json.dumps(R['island'], ensure_ascii=False)); print('result', json.dumps(R['result'], ensure_ascii=False))
for l in LEV: print('  mip %d: hold %d read %d outsideRect %d | points bc %s..%s ao %s rough %s | texels ao %s rough %s bc %s..%s | spill %s' % (l['mip'], l['texelsHoldingAPoint'], l['texelsReadByBilinear'], l['readTexelsReachingOutsideCleanRectangle'],
      l['valuesAtPoints']['baseColour']['min'], l['valuesAtPoints']['baseColour']['max'], l['valuesAtPoints']['ao'], l['valuesAtPoints']['rough'], l['valuesOfReadTexels']['ao'], l['valuesOfReadTexels']['rough'],
      l['valuesOfReadTexels']['baseColour']['min'], l['valuesOfReadTexels']['baseColour']['max'], json.dumps(l['spill'])))

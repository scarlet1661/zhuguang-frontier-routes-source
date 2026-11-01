# ART-WORLD-03 P1 material sample (Claude): read-only checker of staging-p1-material-sample. Never writes inside the package; the
# report path is resolved to its real location and must lie outside the package. Exit 1 when any check fails.
# Usage: python <package>/source/w03p1_matcheck.py <package dir> <游戏 root> <report json outside the package>
import sys, os, json, hashlib, re, math
import numpy as np
from PIL import Image
PKG, ROOT = (os.path.realpath(a) for a in sys.argv[1:3])
REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(sys.argv[3]))), os.path.basename(sys.argv[3]))
if os.path.normcase(os.path.commonpath([PKG, REP])) == os.path.normcase(PKG):
    raise SystemExit('the report must be written outside the package (real path)')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
M = json.load(open(os.path.join(PKG, 'manifest.json'), encoding='utf-8')); PAR = json.load(open(os.path.join(PKG, 'params', 'material_params.json'), encoding='utf-8')); R = []


def chk(name, ok, detail):
    R.append({'check': name, 'ok': bool(ok), 'detail': detail}); print('%-22s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False, default=str)[:220]), flush=True)


lines = [l.split('  ', 1) for l in open(os.path.join(PKG, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
listed = {p: h for h, p in lines}; files = sorted(os.path.relpath(os.path.join(dp, f), PKG).replace(os.sep, '/') for dp, _, fs in os.walk(PKG) for f in fs)
files = [p for p in files if p != 'SHA256SUMS']; bad = [p for p in files if p not in listed or sha(os.path.join(PKG, p)) != listed[p]]
chk('sha256sums', not bad and set(listed) == set(files), {'files': len(files), 'mismatchOrUnlisted': bad[:4]})
chk('flags', M['flags'] == {'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, M['flags'])
cp, ch = PAR['contract']; pins = {'contract': sha(os.path.join(ROOT, cp)) == ch == M['contract']['sha256'],
                                  'frozenP0': sha(os.path.join(ROOT, M['frozenP0']['path'], 'SHA256SUMS')) == M['frozenP0']['SHA256SUMS']}
chk('pins', all(pins.values()), pins)
names = ['T_W03_%s_%s.png' % (s, c) for s in ('Regolith', 'Rock') for c in ('BC', 'N', 'ORM')]
present = sorted(os.listdir(os.path.join(PKG, 'textures')))
chk('sixMaps', present == sorted(names), {'textures': present})
IM = {}; fmt = []
for n in names:
    im = Image.open(os.path.join(PKG, 'textures', n)); fmt.append((n, im.format, im.mode, im.size)); IM[n] = np.asarray(im.convert('RGB')).astype(np.float64)
N = PAR['texture']['sizePx']
chk('format', all(f[1] == 'PNG' and f[2] == 'RGB' and f[3] == (N, N) for f in fmt), {'expected': ['PNG', 'RGB', [N, N]], 'bad': [f for f in fmt if not (f[1] == 'PNG' and f[2] == 'RGB' and f[3] == (N, N))]})
lin = lambda c: np.where(c / 255 > 0.04045, ((c / 255 + 0.055) / 1.055) ** 2.4, c / 255 / 12.92)
orm, bcs, nrm = {}, {}, {}
for s in ('Regolith', 'Rock'):
    O = IM['T_W03_%s_ORM.png' % s]; orm[s] = {'metallicMax': float(O[..., 2].max()), 'aoRange': [float(O[..., 0].min() / 255), float(O[..., 0].max() / 255)],
                                              'roughRange': [float(O[..., 1].min() / 255), float(O[..., 1].max() / 255)]}
    B = lin(IM['T_W03_%s_BC.png' % s]); tgt = np.array(PAR['sets'][s]['baseColorMeanLinear']); mean = B.reshape(-1, 3).mean(0)
    clip = float(((IM['T_W03_%s_BC.png' % s] <= 0) | (IM['T_W03_%s_BC.png' % s] >= 255)).any(2).mean()); L = B @ np.array([0.2126, 0.7152, 0.0722])
    bcs[s] = {'meanLinear': mean.round(4).tolist(), 'targetLinear': tgt.tolist(), 'maxRelErr': float(np.abs(mean / tgt - 1).max()), 'clippedShare': clip, 'lumRelStd': float(L.std() / L.mean())}
    Nn = IM['T_W03_%s_N.png' % s] / 255 * 2 - 1; ln = np.linalg.norm(Nn, axis=2)
    nrm[s] = {'lenShareIn0.97-1.03': float(((ln > 0.97) & (ln < 1.03)).mean()), 'zMin': float(Nn[..., 2].min()), 'meanXY': Nn[..., :2].reshape(-1, 2).mean(0).round(4).tolist()}
chk('ormChannels', all(o['metallicMax'] == 0 and o['aoRange'][0] >= 0.5 and 0.75 <= o['roughRange'][0] and o['roughRange'][1] <= 1.0 for o in orm.values()), orm)
chk('baseColor', all(b['maxRelErr'] <= 0.02 and b['clippedShare'] < 0.001 and 0.02 < b['lumRelStd'] < 0.35 for b in bcs.values()), bcs)
chk('normalVectors', all(v['lenShareIn0.97-1.03'] > 0.999 and v['zMin'] > 0.02 and max(abs(x) for x in v['meanXY']) < 0.02 for v in nrm.values()), nrm)
# DirectX convention: re-derive from the 16-bit source heights; the OpenGL sign must fit much worse
dx = {}; TS = json.load(open(os.path.join(PKG, 'source', 'heights', 'tex_stats.json'), encoding='utf-8'))
for s in ('Regolith', 'Rock'):
    H = np.asarray(Image.open(os.path.join(PKG, 'source', 'heights', 'H_W03_%s.png' % s))).astype(np.float64) * TS['sets'][s]['heightScaleMPerUnit']; px = TS['tileM'] / TS['sizePx']
    du = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * px); dv = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * px)
    Nn = IM['T_W03_%s_N.png' % s] / 255 * 2 - 1; Nn /= np.linalg.norm(Nn, axis=2)[..., None]
    def err(sg):
        n = np.dstack([-du, sg * -dv, np.ones_like(H)]); n /= np.linalg.norm(n, axis=2)[..., None]; return float(np.degrees(np.arccos(np.clip((n * Nn).sum(2), -1, 1))).mean())
    dx[s] = {'meanErrDeg_DirectX': round(err(1), 3), 'meanErrDeg_OpenGL': round(err(-1), 3)}
chk('normalDirectX', all(v['meanErrDeg_DirectX'] < 2.0 and v['meanErrDeg_OpenGL'] > 3 * max(v['meanErrDeg_DirectX'], 0.3) for v in dx.values()), dx)
edge = {}
for n, A in IM.items():
    inner = float(np.abs(np.diff(A, axis=1)).mean()); wu = float(np.abs(A[:, 0] - A[:, -1]).mean()); innerv = float(np.abs(np.diff(A, axis=0)).mean()); wv = float(np.abs(A[0] - A[-1]).mean())
    edge[n] = {'wrapU/inner': round(wu / max(inner, 1e-9), 3), 'wrapV/inner': round(wv / max(innerv, 1e-9), 3)}
chk('tileEdges', all(v['wrapU/inner'] <= 1.5 and v['wrapV/inner'] <= 1.5 for v in edge.values()), edge)
grain = {}; light = {}
for s in ('Regolith', 'Rock'):
    L = lin(IM['T_W03_%s_BC.png' % s]) @ np.array([0.2126, 0.7152, 0.0722]); P2 = np.abs(np.fft.fft2(L - L.mean())) ** 2; k = np.fft.fftfreq(L.shape[0]) * L.shape[0]
    KR = np.hypot(*np.meshgrid(k, k)); grain[s] = round(float(P2[KR > L.shape[0] / 4].sum() / P2.sum()), 4)
    Nn = IM['T_W03_%s_N.png' % s] / 255 * 2 - 1; cs = []
    for az in range(0, 360, 45):
        l = np.array([math.cos(math.radians(az)) * math.cos(math.radians(30)), math.sin(math.radians(az)) * math.cos(math.radians(30)), math.sin(math.radians(30))])
        cs.append(abs(float(np.corrcoef(L.ravel(), (Nn @ l).ravel())[0, 1])))
    light[s] = round(max(cs), 3)
chk('noFineGrain', all(v <= 0.10 for v in grain.values()), {'shareOfLuminanceVarianceBelow4px': grain, 'limit': 0.10})
chk('noBakedLight', all(v <= 0.3 for v in light.values()), {'maxAbsCorrBaseColourVsNdotL': light, 'limit': 0.3})
finite = []


def walk(o, p):
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, p + '.' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, '%s[%d]' % (p, i))
    elif isinstance(o, float) and not math.isfinite(o):
        finite.append(p)
walk(PAR, 'params'); walk(TS, 'texStats')
mats = PAR['materials']; need = {'MI_W01_MoonRegolith': ('tileNearM', 'tileFarM', 'farBlendStartM', 'normalStrength', 'tintFar'), 'MI_W01_MinePitRock': ('tileNearM', 'normalStrength'),
                                 'MI_W03_DumpRock': ('tileNearM', 'tint', 'normalStrength'), 'MI_W03_HaulRoad': ('set', 'tileNearM', 'tint', 'normalStrength')}
miss = [(m, k) for m, ks in need.items() for k in ks if k not in mats.get(m, {})]
vm = PAR['vertexColourMasks']; maskok = all(k in vm for k in ('R_rockBlend', 'G_dust', 'B_mineralPowder')) and 'A = 1' in vm['source']
sets = 'Rock' in mats['MI_W03_DumpRock']['textures'] and mats.get('MI_W03_HaulRoad', {}).get('set') == 'Regolith'      # two shared sets, no third
chk('paramsComplete', not finite and not miss and maskok and sets, {'nonFinite': finite, 'missing': miss, 'masksPerContract': maskok, 'twoSharedSets': sets})
pv = sorted(os.listdir(os.path.join(PKG, 'previews')))
chk('boards', 1 <= len(pv) <= 2 and all('CPU' in b['label'] and '非实机' in b['label'] for b in M['boards']) and pv == sorted(b['file'].split('/')[-1] for b in M['boards']), {'previews': pv})
rd = open(os.path.join(PKG, 'README.md'), encoding='utf-8').read(); heads = re.findall(r'^## (.+)$', rd, re.M); hits = []
ABS = re.compile(r'(?<![A-Za-z])[A-Za-z]:[\\/]+(?!Windows[\\/]+Fonts)[^\s"\']{3,}|' + '/' + 'Us' + r'ers/[^\s"\']+')
for dp, _, fs in os.walk(PKG):
    for f in fs:
        p = os.path.join(dp, f)
        if f.endswith(('.py', '.json', '.md')):
            hits += [(os.path.relpath(p, PKG), m.group(0)[:50]) for m in ABS.finditer(open(p, encoding='utf-8').read())]
        elif f.endswith('.blend'):                                           # every texture reference must be //../textures/ (either slash)
            b = open(p, 'rb').read(); refs = re.findall(rb'[\x20-\x7e]*textures[\\/]T_W03_\w+\.png', b)
            if b[:7] != b'BLENDER' or not refs or any(not re.fullmatch(rb'//\.\.[\\/]textures[\\/]T_W03_\w+\.png', r) for r in refs):
                hits.append((os.path.relpath(p, PKG), 'texture paths not relative (or blend compressed)'))
            if re.search(rb'[A-Za-z]:[\\/]+Users|work-p1mat', b):
                hits.append((os.path.relpath(p, PKG), 'absolute / work path in blend'))
chk('readmeAndPaths', heads and heads[0].startswith('0 边界') and 'CPU' in rd and not hits, {'firstSection': heads[:1], 'pathProblems': hits[:4]})
ok = all(r['ok'] for r in R)
json.dump({'package': os.path.basename(PKG), 'ok': ok, 'checks': R}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_MATCHECK', 'OK' if ok else 'FAILED', '%d/%d' % (sum(r['ok'] for r in R), len(R)), flush=True)
sys.exit(0 if ok else 1)

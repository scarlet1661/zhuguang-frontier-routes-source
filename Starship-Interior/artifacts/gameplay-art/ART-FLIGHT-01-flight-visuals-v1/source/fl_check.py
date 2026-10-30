# ART-FLIGHT-01 checks (CPU, read only, no Blender). Exit 1 if any check fails, 2 if the report path is refused.
# interfaces parse, carry their schema, contain no NaN / Inf and reference only files present in the package; textures: power-of-two
# sizes, declared channels / colour space, zero sprite margins, flipbook cells zero inside the pilot's central clear radius and on the
# last frame, tileable seam of the flow mask; FBX units / triangles / degenerate faces / no collision proxies / no coplanar overlap > 1 mm2
# in the opaque marker meshes; state mapping closed for
# every invalid or unknown input (MAIN183 phases and cues only, one-shots from FCursor only); CPU luminance verdict (TRANSIT r2 targets,
# centre ellipse zero); atmosphere units and body radii, airless moon has no Rayleigh, reference renders finite; markers: no collision,
# LOD order, MAIN235 placement; referenced contracts / fonts by SHA-256; frozen packages untouched; in-memory negative tests; files and flags.
# Report policy (same as the UI packages): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report must resolve
# outside the checked package and outside every frozen package, otherwise exit 2 and nothing is written. A work dir writes reports/check.json.
# Usage: python fl_check.py <package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, json, hashlib, math, re
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, os.path.join(KIT, 'source'))
import numpy as np
from PIL import Image
import fbx_raw as FR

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
FROZEN_PKGS = [GA + 'ART-GP-006-NPC-engineer-v1/staging-p1-r3', GA + 'ART-GP-007-interceptor-visual-v1/staging-p2', GA + 'ART-GP-008-combat-feedback-v1/staging-p1',
               GA + 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4', GA + 'ART-UI-01-interface-rebuild-v1/staging-b3', GA + 'ART-UI-02-repair-crew-v1/staging-p2',
               GA + 'ART-UI-03-flight-guidance-proposal/staging-p0', GA + 'ART-UI-03-flight-guidance-v1/staging-p1', GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p0',
               GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p0-fold', GA + 'ART-FUT-TRANSIT-01-concept-r2/staging']
PHASES = {'inactive', 'invalid', 'orbital_depart', 'charge', 'cruise', 'exit', 'orbital_arrive', 'local_approach_ready', 'manual', 'rejoin'}
CUES = {'None', 'ChargeStarted', 'CruiseStarted', 'ExitStarted', 'Interrupted', 'ExitCompleted'}
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(rel):
    return json.load(open(os.path.join(KIT, rel), encoding='utf-8'))


def walk_values(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk_values(v, path + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_values(v, '%s[%d]' % (path, i))
    else:
        yield path, o


def iface_problems(docs, kit):
    pr = []
    for name, doc in docs.items():
        if not str(doc.get('schema', '')).startswith('flight01-'):
            pr.append([name, 'schema'])
        for p, v in walk_values(doc):
            if isinstance(v, float) and not math.isfinite(v):
                pr.append([name, p, 'non-finite'])
            if isinstance(v, str) and re.match(r'^(fbx|textures)/[\w./-]+\.(fbx|png)$', v) and not os.path.isfile(os.path.join(kit, v)):
                pr.append([name, p, 'missing file', v])
    return pr


# 1 interfaces
DOCS = {n: load(n + '.json') for n in ('effects', 'atmosphere', 'markers')}
ip = iface_problems(DOCS, KIT)
check('interfacesParseAndReference', not ip, problems=ip[:10], references=sum(1 for d in DOCS.values() for p, v in walk_values(d) if isinstance(v, str) and re.match(r'^(fbx|textures)/', v)))


# 2 textures
def tex_problems(meta, kit):
    pr = []
    for n, t in meta.items():
        p = os.path.join(kit, 'textures', t['file'])
        if not os.path.isfile(p):
            pr.append([n, 'missing']); continue
        im = Image.open(p); a = np.asarray(im, dtype=np.float64)
        if im.size != (t['width'], t['height']) or (t['width'] & (t['width'] - 1)) or (t['height'] & (t['height'] - 1)):
            pr.append([n, 'size', im.size]); continue
        if t['channels'] == 'L8' and im.mode != 'L':
            pr.append([n, 'mode', im.mode])
        if t.get('marginPx'):
            m = t['marginPx']; edge = np.concatenate([a[:m].ravel(), a[-m:].ravel(), a[:, :m].ravel(), a[:, -m:].ravel()])
            if edge.max() > 0:
                pr.append([n, 'margin not zero', float(edge.max())])
        if t['kind'] == 'flipbook':
            g = t['grid'][0]; cs = t['width'] // g; cells = [a[r * cs:(r + 1) * cs, c * cs:(c + 1) * cs] for r in range(g) for c in range(g)]
            cc = (np.arange(cs) + 0.5) / cs - 0.5; rc = np.hypot(*np.meshgrid(cc, cc)) * 2
            if cells[-1].max() > 0:
                pr.append([n, 'last frame not zero'])
            if any(cl[rc < t.get('clearInnerRadius', 0.0)].max() > 0 for cl in cells):
                pr.append([n, 'pixels inside the clear radius'])
            if any(np.concatenate([cl[:3].ravel(), cl[-3:].ravel(), cl[:, :3].ravel(), cl[:, -3:].ravel()]).max() > 0 for cl in cells):
                pr.append([n, 'cell margin (3 px) not zero'])
        if t.get('tileable'):
            seam = np.abs(np.r_[a[:, 0] - a[:, -1], a[0] - a[-1]]).mean(); inner = np.abs(np.r_[np.diff(a, axis=1).ravel(), np.diff(a, axis=0).ravel()]).mean()
            if seam > 2.0 * inner:
                pr.append([n, 'loop seam', round(float(seam), 3), round(float(inner), 3)])
    return pr


TEXM = load('textures/textures.json')
tp = tex_problems(TEXM, KIT)
AR = load('reports/atmo-render.json'); ramps = {k: v for k, v in AR.items() if '|' in k}
for k, v in ramps.items():
    im = Image.open(os.path.join(KIT, 'textures', v['file']))
    if im.size != (v['width'], v['height']) or im.mode != 'RGB' or v['nan']:
        tp.append([k, 'ramp', im.size, im.mode, v['nan']])
check('textureRules', not tp, textures=len(TEXM), ramps=len(ramps), problems=tp[:10])

def coplanar_hits(V, T, min_mm2=1.0):
    """Opaque meshes: pairs of triangles in one plane (any orientation, float64, 1e-4 cm) overlapping by more than min_mm2 (z-fighting)."""
    P = V[T]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None]; d = (N * P[:, 0]).sum(1)
    dot = N @ N.T; cand = np.argwhere(np.triu((np.abs(dot) > 1 - 1e-9) & (np.abs(d[:, None] - np.sign(dot) * d[None, :]) < 1e-4), 1))

    def clip(s, c):
        for i in range(3):
            a, q = c[i], c[(i + 1) % 3]; inp, s = s, []
            if not inp:
                break
            side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
            for j in range(len(inp)):
                p, r = inp[j], inp[(j + 1) % len(inp)]; sp, sr = side(p), side(r)
                if sr >= 0:
                    if sp < 0:
                        t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                    s.append(r)
                elif sp >= 0:
                    t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
        return s
    hits = []
    for i, j in cand:
        n = N[i]; u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
        A_, B_ = [[(float(p @ u), float(p @ w)) for p in P[k]] for k in (i, j)]
        A_, B_ = [t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]] for t in (A_, B_)]
        s = clip(list(A_), B_)
        ar = (.5 * abs(sum(s[k][0] * s[k - 1][1] - s[k - 1][0] * s[k][1] for k in range(len(s)))) if len(s) > 2 else 0.0) * 100.0
        if ar > min_mm2:
            hits.append([int(i), int(j), round(ar, 3)])
    return hits


# 3 FBX units, triangles, degenerate faces, no collision proxies; opaque marker meshes: no coplanar overlap > 1 mm2 across all their parts
GEO = load('reports/geometry.json'); fp = []; tri_total = 0; cop = {}
for fn in sorted(os.listdir(os.path.join(KIT, 'fbx'))):
    path = os.path.join(KIT, 'fbx', fn); top = FR.parse_fbx(path); gs = FR.props70(FR.find(top, 'GlobalSettings')[0])
    if gs.get('UnitScaleFactor', [None])[-1] != 1.0:
        fp.append([fn, 'UnitScaleFactor'])
    objs = FR.find(top, 'Objects')[0][2]
    names = [m[1][1].split(b'\x00')[0].decode() for m in FR.find(objs, 'Model')]
    if any(n.startswith(('UCX_', 'UBX_', 'USP_', 'UCP_')) for n in names):
        fp.append([fn, 'collision proxy'])
    tris = 0; parts = []; conns = [c[1] for c in FR.find(FR.find(top, 'Connections')[0][2], 'C')]
    for mdl in FR.find(objs, 'Model'):
        n = mdl[1][1].split(b'\x00')[0].decode()
        if mdl[1][2] != b'Mesh':                                            # empty part roots (Null) carry no geometry
            continue
        geo = [g for g in FR.find(objs, 'Geometry') if g[1][0] in {c[1] for c in conns if c[2] == mdl[1][0]}]
        if len(geo) != 1:
            fp.append([fn, n, 'mesh model without one geometry', len(geo)]); continue
        V = FR.find(geo[0][2], 'Vertices')[0][1][0]; polys, cur = [], []
        for k in FR.find(geo[0][2], 'PolygonVertexIndex')[0][1][0]:
            cur.append(-k - 1 if k < 0 else k)
            if k < 0:
                polys.append(cur); cur = []
        Vv = np.array(V, dtype=np.float64).reshape(-1, 3); T = np.array([(p[0], p[i], p[i + 1]) for p in polys for i in range(1, len(p) - 1)])
        v32 = Vv.astype(np.float32).astype(np.float64); c = np.cross(v32[T[:, 1]] - v32[T[:, 2]], v32[T[:, 0]] - v32[T[:, 2]])
        if ((c ** 2).sum(1) < 1e-8).any():
            fp.append([fn, n, 'degenerate faces', int(((c ** 2).sum(1) < 1e-8).sum())])
        if fn.startswith('SM_MK_'):
            lp = FR.props70(mdl)
            parts.append((Vv, T + sum(len(p[0]) for p in parts), any(lp.get(k) not in (None, [0.0, 0.0, 0.0], [1.0, 1.0, 1.0]) for k in ('Lcl Translation', 'Lcl Rotation', 'Lcl Scaling'))))
        tris += len(T)
    if len(parts) > 1 and any(p[2] for p in parts):                         # several parts are compared in one frame only if none is moved
        fp.append([fn, 'part transform not identity (coplanar test needs one frame)'])
    if parts:
        cop[fn] = coplanar_hits(np.vstack([p[0] for p in parts]), np.vstack([p[1] for p in parts]))
        if cop[fn]:
            fp.append([fn, 'coplanar overlaps > 1 mm2', len(cop[fn]), cop[fn][:3]])
    key = fn[:-4]
    if key in GEO and GEO[key].get('triangles') != tris:
        fp.append([fn, 'triangles', tris, GEO[key].get('triangles')])
    tri_total += tris
check('fbxUnitsTrianglesNoCollision', not fp, files=len(os.listdir(os.path.join(KIT, 'fbx'))), triangles=tri_total, coplanarOverlapsOpaque={k: len(v) for k, v in cop.items()},
      problems=fp[:10])


# 4 state mapping closed
def mapping_problems(eff):
    sm = eff['stateMapping']; pr = []
    need = ['Valid == false', 'View == "interior" (walking)', 'unknown Phase / unknown Cue', 'level off']
    pr += [['off missing', n] for n in need if n not in sm['off']]
    pr += [['unknown phase', v['phase']] for v in sm['continuous'].values() if v['phase'] not in PHASES]
    pr += [['unknown cue', k] for k in sm['oneShots'] if k not in CUES]
    if 'FCursor' not in sm['clear']['onBindViewChangeLoadResume'] or 'never' not in sm['interrupted']:
        pr.append('one-shot edge rule')
    if eff['runtime']['defaultEnabled'] is not False or not eff['runtime']['noScreenEffects'] or eff['runtime']['collision'] is not False:
        pr.append('runtime flags')
    return pr


EFF = DOCS['effects']; mp = mapping_problems(EFF)
check('stateMappingClosed', not mp, continuous=sorted(EFF['stateMapping']['continuous']), oneShots=sorted(EFF['stateMapping']['oneShots']), problems=mp)

# 5 CPU luminance estimate against TRANSIT r2
LUM = load('reports/luminance.json'); lp = [k for k, v in LUM['verdict'].items() if not v]
check('luminanceSafety', not lp, verdict=LUM['verdict'], assumption=LUM['assumption'], failed=lp)


# 6 atmosphere
def atmo_problems(atm):
    pr = []; exp = {'agri_world': 6000.0, 'mining_moon': 1800.0}
    for bid, r in exp.items():
        b = atm['bodies'].get(bid)
        if not b:
            pr.append([bid, 'missing']); continue
        u = b['ueSkyAtmosphere']
        if abs(u['BottomRadius_km'] - r) > 1e-6 or u['AtmosphereHeight_km'] <= 0:
            pr.append([bid, 'radius / height', u['BottomRadius_km'], u['AtmosphereHeight_km']])
        for k in ('RayleighScattering_perKm', 'MieScattering_perKm', 'MieAbsorption_perKm', 'OtherAbsorption_perKm', 'GroundAlbedo_linear'):
            if any((not math.isfinite(x)) or x < 0 for x in u[k]):
                pr.append([bid, k])
        if not 0 <= u['MieAnisotropy'] < 1:
            pr.append([bid, 'anisotropy'])
    if any(x > 0 for x in atm['bodies']['mining_moon']['ueSkyAtmosphere']['RayleighScattering_perKm']):
        pr.append(['mining_moon', 'Rayleigh must stay 0 (no blue shell)'])
    return pr


ap = atmo_problems(DOCS['atmosphere']) + [[k, 'render NaN'] for k, v in AR.items() if v.get('nan')]
check('atmosphereParameters', not ap, bodies=sorted(DOCS['atmosphere']['bodies']), problems=ap)

# 7 markers
MKD = DOCS['markers']; lod = MKD['lod']; mk = []
if 'NoCollision' not in MKD['collision']:
    mk.append('collision')
if not lod['lod0MaxM'] < lod['lod1MaxM'] < lod['farFadeStartM'] < lod['farCardMaxM']:
    mk.append(['lod order', lod])
if 'MAIN235' not in MKD['placement']['source'] or '<left|right>' not in MKD['placement']['source']:
    mk.append('placement source')
if MKD['buoy']['meshes']['LOD0']['triangles'] <= MKD['buoy']['meshes']['LOD1']['triangles']:
    mk.append('LOD triangles')
check('markersRules', not mk, lod=lod, problems=mk)

# 8 referenced contracts / fonts by SHA-256 (read only)
ref = load('source/fl_reuse.json')
rp = [r['path'] for r in ref['files'] if not os.path.isfile(os.path.join(ROOT, r['path'])) or sha(os.path.join(ROOT, r['path'])) != r['sha256']]
check('referencesBySha', not rp, files=len(ref['files']), mismatches=rp)

# 9 frozen packages untouched
fz, counted = [], {}
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); s = os.path.join(d, 'SHA256SUMS.txt')
    if not os.path.isfile(s):
        fz.append([p, 'no SHA256SUMS.txt']); continue
    listed = {}
    for ln in open(s, encoding='utf-8-sig').read().splitlines():
        if ln.strip():
            h, f = ln.split(None, 1); listed[f.strip().lstrip('*').replace('\\', '/')] = h
    actual = {os.path.relpath(os.path.join(a, f), d).replace('\\', '/') for a, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS.txt'}
    badf = [f for f, h in listed.items() if not os.path.isfile(os.path.join(d, f)) or sha(os.path.join(d, f)) != h]
    counted[p.split('/', 3)[-1]] = len(listed)
    if badf or actual - set(listed):
        fz.append([p, badf[:3], sorted(actual - set(listed))[:3]])
check('frozenPackagesUntouched', not fz, packages=len(counted), problems=fz)

# 10 negative tests (in memory / temporary copies outside the package are never written)
NEG = {}
e2 = json.loads(json.dumps(DOCS['effects'])); e2['effects']['sheath']['emissive'] = float('nan')
NEG['nanValue'] = len(iface_problems({'effects': e2}, KIT)) > 0
e3 = json.loads(json.dumps(DOCS['effects'])); e3['effects']['sheath']['fbx'] = 'fbx/SM_FX_Missing.fbx'
NEG['missingReference'] = len(iface_problems({'effects': e3}, KIT)) > 0
e4 = json.loads(json.dumps(EFF)); e4['stateMapping']['off'] = [x for x in e4['stateMapping']['off'] if 'unknown' not in x]
NEG['unknownStateNotOff'] = len(mapping_problems(e4)) > 0
e5 = json.loads(json.dumps(EFF)); e5['stateMapping']['oneShots']['Docked'] = {}
NEG['inventedCue'] = len(mapping_problems(e5)) > 0
a2 = json.loads(json.dumps(DOCS['atmosphere'])); a2['bodies']['mining_moon']['ueSkyAtmosphere']['RayleighScattering_perKm'] = [0.005, 0.013, 0.03]
NEG['moonBlueShell'] = len(atmo_problems(a2)) > 0
NEG['ellipseLeak'] = (lambda v: not all(v.values()))(dict(LUM['verdict'], centreEllipseZero=False))
NEG['coplanarDuplicate'] = len(coplanar_hits(np.array([[0, 0, 5.0], [10, 0, 5], [0, 10, 5], [1, 1, 5], [11, 1, 5], [1, 11, 5]]), np.array([[0, 1, 2], [3, 5, 4]]))) == 1
check('negativeTests', all(NEG.values()), caught=NEG)

# 11 files and flags
need = ['README.md', 'effects.json', 'atmosphere.json', 'markers.json', 'source/FlightVisuals_source.blend', 'source/fl_params.json', 'source/fl_textures.py', 'source/fl_geometry.py',
        'source/fl_view.py', 'source/fl_atmo.py', 'source/fl_build.py', 'source/fl_render.py', 'source/fl_boards.py', 'source/fl_check.py', 'source/fbx_raw.py',
        'source/fl_reuse.json', 'source/package_fl.py', 'reports/geometry.json', 'reports/luminance.json', 'reports/atmo-render.json', 'textures/textures.json',
        'previews/Q1-quantum-cockpit.png', 'previews/Q2-quantum-external-safety.png', 'previews/A1-agri-world-atmosphere.png', 'previews/A2-mining-moon-candidate.png',
        'previews/M1-navigation-buoy.png'] + (['manifest.json', 'reports/check-modes.json'] if PACKAGE or FROZEN else [])
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
blend1 = [f for a, _, fs in os.walk(KIT) for f in fs if f.endswith('.blend1')]
fl, cm = [], []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = load('manifest.json'); fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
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

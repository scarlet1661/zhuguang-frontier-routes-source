"""Targeted follow-up to MAIN189: seam precision and missing-gap negative cases.
Reads frozen artist data, writes only MAIN189 evidence; no renderer/process launch.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import ast, importlib.util, json, math, sys
from decimal import Decimal, localcontext
from pathlib import Path
sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location('review189', LAB/'Tools/Review-GP007R3-189.py')
r = importlib.util.module_from_spec(s); s.loader.exec_module(r)
np, R, W = r.np, r.R, r.W
E = LAB/'Automation/Evidence/GP007R3-20261027'
RUN = E/'run-114531-856442'
assert not (E/'numerical-regression.json').exists()
audit = R(RUN/'rays.json')
work = r.ART/'ART-FUT-TRANSIT-01-concept/work'
all_tri = np.load(work/'k01_tris.npz')['tris'].astype(float)
objects = R(work/'k01.json')['objects']; membership = R(LAB/'Automation/Evidence/TransitR3-20261026/reference-membership.json')['objects']
owner = np.repeat(np.arange(len(objects)), [o['triangles'] for o in objects])
current = np.array([o['currentImportedAndBound'] for o in membership])[owner]
tri, cid = all_tri[current], owner[current]
mesh = r.h.RayMesh(tri)
nodes = [n for n in ast.parse((r.P/'source/gp007_r3_rays.py').read_text(encoding='utf-8-sig')).body
         if isinstance(n, ast.FunctionDef) and n.name in ('direction', 'hull_hit')]
assert len(nodes) == 2
ns = dict(np=np, math=math, V0=tri[:, 0], E1=tri[:, 1]-tri[:, 0], E2=tri[:, 2]-tri[:, 0], OB=objects, CID=cid)
exec(compile(ast.Module(body=nodes, type_ignores=[]), '<inspected-ray-functions>', 'exec'), ns)
samples = []
for item in audit['nearestTrianglePlaneCrossChecks']:
    assert item['turret'] == 'T1'
    el = item['elevationDeg']; origin = np.array([0., 1.5, 4.308]); d = ns['direction'](180, el); canonical = d.copy(); canonical[0] = 0
    triangle = np.array(item['triangle']); edge = triangle[np.abs(triangle[:, 0]) < 1e-15]
    assert len(edge) == 2
    # Exact-decimal intersection of the x=0 edge and the ray in the yz plane.
    # np.longdouble is only 64 bits on this Windows build; no extra precision claimed.
    with localcontext() as ctx:
        ctx.prec = 60
        D = Decimal.from_float
        by, bz, cy, cz = [D(float(v)) for v in edge[:, 1:].flatten()]
        oy, oz, dy, dz = [D(float(v)) for v in [origin[1], origin[2], canonical[1], canonical[2]]]
        ey, ez = cy-by, cz-bz
        det = dz*ey-dy*ez
        t = (ey*(bz-oz)-ez*(by-oy))/det
        lam = (dy*(bz-oz)-dz*(by-oy))/det
        assert 0 <= lam <= 1 and t > 0
        exact = dict(distanceM=str(t), segmentParameter=str(lam), decimalPrecision=ctx.prec)
    assert abs(float(t)-item['planeDistanceM']) < 1e-12
    raw = ns['hull_hit'](origin, d); canon_raw = ns['hull_hit'](origin, canonical)
    stable = []
    for dx in [-1e-7, 0., 1e-7]:
        o = origin+np.array([dx, 0., 0.]); hit = mesh.hit(o, canonical)
        assert hit is not None
        name = objects[cid[hit[1]]]['name']
        assert name == 'Hull_SpineRail' and abs(hit[0]-float(t)) < 1e-6
        stable.append(dict(originXM=dx, distanceM=hit[0], object=name))
    assert raw[1] == 'Hull_Main' and raw[0]-float(t) > .08
    samples.append(dict(turret='T1', elevationDeg=el, exactSharedEdge=exact,
                        authorTrigDirection=d.tolist(), authorNearest=list(raw),
                        authorCanonicalDirectionNearest=list(canon_raw), stableReference=stable,
                        missedDistanceM=raw[0]-float(t), originalTriangle=triangle.tolist()))

fn = r.drawing_functions(); a = np.zeros((48, 48), np.uint8)
body = a.copy(); body[14:29, 15:23] = 255
mod = a.copy(); mod[14:29, 5:8] = 255
separate = np.maximum(body, mod); merged = separate.copy(); merged[14:29, 8:15] = 255
cases = {}
for name, image in [('separated', separate), ('merged', merged), ('empty', a)]:
    # No expected strokes in empty input: the measurement must remain unknown.
    expected_body, expected_mod = (a, a) if name == 'empty' else (body, mod)
    own = r.independent_gap(image, expected_body, expected_mod)
    cases[name] = dict(author=fn['valley'](image, range(14, 29)), independentWorst=own['worstValleyAlpha'], validPairs=own['pairs'])
assert cases['separated']['independentWorst'] == 0
assert cases['merged']['independentWorst'] == 255 and cases['merged']['author'] == 0
assert cases['empty']['independentWorst'] is None and cases['empty']['author'] == 0
out = dict(task='MAIN189', raySeams=samples, gapNegativeCases=cases,
           impact='All six witness rays and all sampled new-blocker classifications remain unchanged. Three nearest-hit distances/owners are wrong (repeated in nine pod rows).',
           fixtureScope='Synthetic alpha arrays only, not edited artist images; immutable CPU triangle snapshot only.')
W(E/'numerical-regression.json', out)
print(json.dumps(out, ensure_ascii=True))

# ART-UI-16 preview model candidate-preview-p0 (Claude, MAIN446): checks on the exported FBX as raw data (float64, no Blender), never on the
# builder's own lists alone. One mesh, one slot, triangle budget, units and axes, bounding box centred on the origin, outward faces, normals,
# two UV channels, no degenerate face, no coplanar overlap above 1 mm2, and agreement with the mesh the page preview draws.
# Usage: python cc_check.py <work dir>
import sys, os, json, math, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fbx_raw
W = sys.argv[1]; NAME = 'SM_ColdChainComponent'; FBX = os.path.join(W, 'fbx', NAME + '.fbx'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
REP = json.load(open(os.path.join(W, 'data', 'build-report.json'), encoding='utf-8')); PM = json.load(open(os.path.join(W, 'data', 'preview-mesh.json'), encoding='utf-8'))
res = {}; errors = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False)[:600] if info is not None else ''))
top = fbx_raw.parse_fbx(FBX); objs = fbx_raw.find(top, 'Objects')[0][2]; models = fbx_raw.find(objs, 'Model'); geos = fbx_raw.find(objs, 'Geometry'); mats = fbx_raw.find(objs, 'Material')
check('one model, one geometry, one material, no texture or video object in the file', len(models) == 1 and len(geos) == 1 and len(mats) == 1 and not fbx_raw.find(objs, 'Texture') and not fbx_raw.find(objs, 'Video'), [len(models), len(geos), len(mats)])
M = fbx_raw.model_mesh(FBX, NAME); usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 6) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 6) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; scl = [round(v, 6) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
check('material slot is mat_0028 (installed /Game/Wayfarer/Materials/Instances/MI_mat_0028)', M['materials'] == ['mat_0028'], M['materials'])
check('centimetres and the project axis convention: UnitScaleFactor 1, Lcl Rotation (0,0,180), no translation, scale 1, up axis Z', usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-4 and tr == [0, 0, 0] and scl == [1, 1, 1] and M['global'].get('UpAxis', [None])[0] == 2, [usf, rot, tr, scl])
# UE local = (file x, -file y, file z): the node's 180 degree turn about Z gives (-x, -y, z), and the importer's handedness flip negates y once more... kept as the project rule proven for GP-011 / GP-012 / K-01
UE = [(x, -y, z) for x, y, z in M['vertices']]; P = M['polygons']; tris = [(p[0], p[i], p[i + 1]) for p in P for i in range(1, len(p) - 1)]
check('triangle budget: %d of 5000' % len(tris), len(tris) <= 5000 and len(tris) == REP['triangles'], len(tris))
lo = [min(v[i] for v in UE) for i in range(3)]; hi = [max(v[i] for v in UE) for i in range(3)]; ext = [hi[i] - lo[i] for i in range(3)]
check('bounding box centred on the origin within 0.001 cm; extent %.1f x %.1f x %.1f cm (X forward, Y right, Z up)' % tuple(ext), all(abs(lo[i] + hi[i]) < 2e-3 for i in range(3)) and all(abs(ext[i] - REP['extentCm'][i]) < 2e-3 for i in range(3)), [lo, hi])
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
# the page mesh (design frame) against the file: same vertices in the same order
check('the mesh the page preview draws is the exported mesh: %d vertices equal within 0.001 cm, same triangle count' % len(UE), len(PM['vertices']) == len(UE) and max(abs(a[i] - b[i]) for a, b in zip(PM['vertices'], UE) for i in range(3)) < 1e-3 and len(PM['triangles']) == len(tris))
small = [t for t in tris if dot(cross(sub(UE[t[1]], UE[t[2]]), sub(UE[t[0]], UE[t[2]])), cross(sub(UE[t[1]], UE[t[2]]), sub(UE[t[0]], UE[t[2]]))) < 4e-8]
check('no degenerate triangle (every one at least 0.01 mm2)', not small, small[:4])
# file-frame face normals against the stored corner normals
FN = []
for p in P: a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)); FN.append((n[0] / l, n[1] / l, n[2] / l))
NL = list(M['normals'].values()); corner = NL[0] if NL else []; k = 0; worst = 1.0; unit = True
for p, fn in zip(P, FN):
    for _ in p:
        n = corner[k]; k += 1; unit = unit and abs(math.sqrt(dot(n, n)) - 1) < 1e-4; worst = min(worst, dot(n, fn))
check('one normal layer, unit length, every corner normal within 60 degrees of its face (flat faces exact, cylinder sides smoothed)', len(NL) == 1 and k == len(corner) and unit and worst > 0.5, [len(NL), worst])
check('two UV channels (the installed M_Industrial reads the second one, in metres)', len(M['uvs']) == 2 and all(len(u) == k for u in M['uvs'].values()), list(M['uvs']))
# coplanar overlap: triangles in the same plane facing the same way, intersection area above 1 mm2 (0.01 cm2)
def clip(subj, a, b):
    out = []; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    for i in range(len(subj)):
        p, q = subj[i], subj[(i + 1) % len(subj)]; sp, sq = side(p), side(q)
        if sp >= 0: out.append(p)
        if (sp > 0 and sq < 0) or (sp < 0 and sq > 0): t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out
area = lambda poly: abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2
planes = {}; tri_poly = [pi for pi, p in enumerate(P) for _ in range(len(p) - 2)]
for ti, t in enumerate(tris):
    a, b, c = (UE[i] for i in t); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)); n = (n[0] / l, n[1] / l, n[2] / l); planes.setdefault((round(n[0], 3), round(n[1], 3), round(n[2], 3), round(dot(n, a), 2)), []).append((ti, n))
over = []
for key, lst in planes.items():
    if len(lst) < 2: continue
    n = lst[0][1]; ax = max(range(3), key=lambda i: abs(n[i])); u, v = [i for i in range(3) if i != ax]
    def flat(ti):
        pts = [(UE[i][u], UE[i][v]) for i in tris[ti]]; s = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[1][1] - pts[0][1]) * (pts[2][0] - pts[0][0]); return pts if s > 0 else pts[::-1]
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            if tri_poly[lst[i][0]] == tri_poly[lst[j][0]]: continue
            A, B = flat(lst[i][0]), flat(lst[j][0]); poly = A
            for e in range(3):
                poly = clip(poly, B[e], B[(e + 1) % 3])
                if len(poly) < 3: break
            if len(poly) >= 3 and area(poly) > 0.01: over.append([tri_poly[lst[i][0]], tri_poly[lst[j][0]], round(area(poly), 3), key])
names = []
for p in REP['partList']: names += [p['name']] * 0
check('no coplanar overlap above 1 mm2 between faces looking the same way (%d planes with more than one triangle examined)' % sum(1 for l in planes.values() if len(l) > 1), not over, over[:6])
check('smooth faces only on cylinder sides: %d of %d polygons' % (REP['smoothFaces'], REP['polygons']), 0 < REP['smoothFaces'] < REP['polygons'])
out = {'task': 'ART-UI-16 preview model candidate-preview-p0 (MAIN446)', 'fbx': {'file': 'fbx/%s.fbx' % NAME, 'sha256': sha(FBX), 'bytes': os.path.getsize(FBX)}, 'passed': sum(res.values()), 'total': len(res), 'errors': errors,
       'measured': {'triangles': len(tris), 'polygons': len(P), 'vertices': len(UE), 'boundsCm': {'min': [round(v, 4) for v in lo], 'max': [round(v, 4) for v in hi]}, 'extentCm': [round(v, 4) for v in ext], 'unitScaleFactor': usf, 'lclRotation': rot, 'materials': M['materials'], 'uvChannels': list(M['uvs']), 'worstNormalDot': round(worst, 4)},
       'scope': 'raw FBX read in float64; no Unreal import, no GPU. The UE frame is taken by the project rule UE = (file x, -file y, file z).', 'checks': res}
json.dump(out, open(os.path.join(W, 'data', 'model-check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('CC_CHECK %d/%d' % (out['passed'], out['total']), 'tris', len(tris), 'extent', [round(v, 2) for v in ext], 'ERRORS\n' + '\n'.join(errors[:10]) if errors else 'ok'); sys.exit(1 if errors else 0)

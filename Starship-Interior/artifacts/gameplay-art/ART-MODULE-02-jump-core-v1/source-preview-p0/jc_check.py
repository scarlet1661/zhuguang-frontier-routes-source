# ART-MODULE-02 jump-core preview model candidate-preview-p0 (Claude, MAIN493): checks on the exported FBX as raw data (float64, no Blender).
# Same reading as UI-16 cc_check.py plus: three slots in order with per-polygon material indices, per-slot triangle counts, contract envelope,
# coplanar overlap in both facings. Usage: python jc_check.py <work dir>
import sys, os, json, math, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import fbx_raw
W = sys.argv[1]; NAME = 'SM_JumpCore'; FBX = os.path.join(W, 'fbx', NAME + '.fbx'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
REP = json.load(open(os.path.join(W, 'data', 'build-report.json'), encoding='utf-8')); PM = json.load(open(os.path.join(W, 'data', 'preview-mesh.json'), encoding='utf-8'))
SLOTS = ['mat_0028', 'mat_0000', 'mat_0003']; res = {}; errors = []
def check(k, v, info=None):
    res[k] = bool(v)
    if not v: errors.append('check failed: %s %s' % (k, json.dumps(info, ensure_ascii=False)[:600] if info is not None else ''))
top = fbx_raw.parse_fbx(FBX); objs = fbx_raw.find(top, 'Objects')[0][2]; models = fbx_raw.find(objs, 'Model'); geos = fbx_raw.find(objs, 'Geometry'); mats = fbx_raw.find(objs, 'Material')
check('one model, one geometry, three materials, no texture or video object', len(models) == 1 and len(geos) == 1 and len(mats) == 3 and not fbx_raw.find(objs, 'Texture') and not fbx_raw.find(objs, 'Video'), [len(models), len(geos), len(mats)])
M = fbx_raw.model_mesh(FBX, NAME); usf = M['global'].get('UnitScaleFactor', [None])[0]; rot = [round(v, 6) for v in M['lcl'].get('Lcl Rotation', [0, 0, 0])]; tr = [round(v, 6) for v in M['lcl'].get('Lcl Translation', [0, 0, 0])]; scl = [round(v, 6) for v in M['lcl'].get('Lcl Scaling', [1, 1, 1])]
# material order = the model's material connections in file order (what the importer turns into slots 0..2)
mid = models[0][1][0]; conns = [c[1] for c in fbx_raw.find(fbx_raw.find(top, 'Connections')[0][2], 'C')]; mname = {m[1][0]: m[1][1].split(b'\x00')[0].decode() for m in mats}
order = [mname[c[1]] for c in conns if c[2] == mid and c[1] in mname]
check('slots in order mat_0028 / mat_0000 / mat_0003 (installed MI_mat_0028 / MI_mat_0000 / MI_mat_0003)', order == SLOTS, order)
lm = fbx_raw.find(geos[0][2], 'LayerElementMaterial')[0]; mp = fbx_raw.find(lm[2], 'MappingInformationType')[0][1][0]; MIDX = fbx_raw.find(lm[2], 'Materials')[0][1][0]
check('centimetres and the project axis convention: UnitScaleFactor 1, Lcl Rotation (0,0,180), no translation, scale 1, up axis Z', usf == 1.0 and rot[:2] == [0, 0] and abs(abs(rot[2]) - 180) < 1e-4 and tr == [0, 0, 0] and scl == [1, 1, 1] and M['global'].get('UpAxis', [None])[0] == 2, [usf, rot, tr, scl])
UE = [(x, -y, z) for x, y, z in M['vertices']]; P = M['polygons']; tris = [(p[0], p[i], p[i + 1]) for p in P for i in range(1, len(p) - 1)]
check('triangle budget: %d of 4000' % len(tris), len(tris) <= 4000 and len(tris) == REP['triangles'], len(tris))
pslot = list(MIDX) if mp == b'ByPolygon' else [MIDX[0]] * len(P); per = {s: sum(len(p) - 2 for p, m in zip(P, pslot) if m == i) for i, s in enumerate(SLOTS)}
check('per-polygon slot indices present and per-slot triangles equal the build (%s)' % per, mp == b'ByPolygon' and len(pslot) == len(P) and per == REP['trianglesPerSlot'] and all(v > 0 for v in per.values()), [mp, per, REP['trianglesPerSlot']])
lo = [min(v[i] for v in UE) for i in range(3)]; hi = [max(v[i] for v in UE) for i in range(3)]; ext = [hi[i] - lo[i] for i in range(3)]
check('bounding box centred on the origin within 0.001 cm; extent %.1f x %.1f x %.1f cm within 160 x 100 x 100 (X front, Y right, Z up)' % tuple(ext), all(abs(lo[i] + hi[i]) < 2e-3 for i in range(3)) and all(abs(ext[i] - REP['extentCm'][i]) < 2e-3 for i in range(3)) and all(e <= m for e, m in zip(ext, (160, 100, 100))), [lo, hi])
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2]); cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
check('the design-frame mesh in data/preview-mesh.json is the exported mesh: %d vertices within 0.001 cm, same triangles and slots' % len(UE), len(PM['vertices']) == len(UE) and max(abs(a[i] - b[i]) for a, b in zip(PM['vertices'], UE) for i in range(3)) < 1e-3 and len(PM['triangles']) == len(tris)
      and PM['triangleSlot'] == [m for p, m in zip(P, pslot) for _ in range(len(p) - 2)])
small = [t for t in tris if dot(cross(sub(UE[t[1]], UE[t[2]]), sub(UE[t[0]], UE[t[2]])), cross(sub(UE[t[1]], UE[t[2]]), sub(UE[t[0]], UE[t[2]]))) < 4e-8]
check('no degenerate triangle (every one at least 0.01 mm2)', not small, small[:4])
FN = []
for p in P: a, b, c = (M['vertices'][i] for i in p[:3]); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)); FN.append((n[0] / l, n[1] / l, n[2] / l))
NL = list(M['normals'].values()); corner = NL[0] if NL else []; k = 0; worst = 1.0; unit = True
for p, fn in zip(P, FN):
    for _ in p: n = corner[k]; k += 1; unit = unit and abs(math.sqrt(dot(n, n)) - 1) < 1e-4; worst = min(worst, dot(n, fn))
check('one normal layer, unit length, every corner normal within 60 degrees of its face', len(NL) == 1 and k == len(corner) and unit and worst > 0.5, [len(NL), worst])
check('two UV channels UVMap / UV1, one value per corner (installed M_Industrial reads the second, in metres)', list(M['uvs']) == ['UVMap', 'UV1'] and all(len(u) == k for u in M['uvs'].values()), list(M['uvs']))
# outward: signed volume of the closed parts is positive in the UE frame after the handedness flip (sum over all triangles of the file mesh)
vol = sum(dot(M['vertices'][t[0]], cross(M['vertices'][t[1]], M['vertices'][t[2]])) for t in tris) / 6
check('faces wound outward (signed volume of the file mesh %.0f cm3 > 0)' % vol, vol > 0, vol)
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
    a, b, c = (UE[i] for i in t); n = cross(sub(b, a), sub(c, a)); l = math.sqrt(dot(n, n)); n = (n[0] / l, n[1] / l, n[2] / l); s = 1 if (n[0], n[1], n[2]) > (0, 0, 0) else -1
    planes.setdefault((round(s * n[0], 3), round(s * n[1], 3), round(s * n[2], 3), round(s * dot(n, a), 2)), []).append((ti, n))
over = {'same': [], 'opposite': []}
for key, lst in planes.items():
    if len(lst) < 2: continue
    n0 = lst[0][1]; ax = max(range(3), key=lambda i: abs(n0[i])); u, v = [i for i in range(3) if i != ax]
    def flat(ti):
        pts = [(UE[i][u], UE[i][v]) for i in tris[ti]]; s = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[1][1] - pts[0][1]) * (pts[2][0] - pts[0][0]); return pts if s > 0 else pts[::-1]
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            if tri_poly[lst[i][0]] == tri_poly[lst[j][0]]: continue
            A, B = flat(lst[i][0]), flat(lst[j][0]); poly = A
            for e in range(3):
                poly = clip(poly, B[e], B[(e + 1) % 3])
                if len(poly) < 3: break
            if len(poly) >= 3 and area(poly) > 0.01: over['same' if dot(lst[i][1], lst[j][1]) > 0 else 'opposite'].append([tri_poly[lst[i][0]], tri_poly[lst[j][0]], round(area(poly), 3), key])
check('no coplanar overlap above 1 mm2, same or opposite facing (%d planes with more than one triangle examined)' % sum(1 for l in planes.values() if len(l) > 1), not over['same'] and not over['opposite'], {k: v[:4] for k, v in over.items()})
check('smooth faces only on cylinder sides: %d of %d polygons' % (REP['smoothFaces'], REP['polygons']), 0 < REP['smoothFaces'] < REP['polygons'])
out = {'task': 'ART-MODULE-02 jump-core preview candidate-preview-p0 (MAIN493)', 'attempt': REP['attempt'], 'fbx': {'file': 'fbx/%s.fbx' % NAME, 'sha256': sha(FBX), 'bytes': os.path.getsize(FBX)}, 'passed': sum(res.values()), 'total': len(res), 'errors': errors,
       'measured': {'triangles': len(tris), 'trianglesPerSlot': per, 'polygons': len(P), 'vertices': len(UE), 'boundsCm': {'min': [round(v, 4) for v in lo], 'max': [round(v, 4) for v in hi]}, 'extentCm': [round(v, 4) for v in ext], 'unitScaleFactor': usf, 'lclRotation': rot,
                    'slots': order, 'uvChannels': list(M['uvs']), 'worstNormalDot': round(worst, 4), 'signedVolumeCm3': round(vol, 1)},
       'scope': 'raw FBX read in float64; no Unreal import, no GPU. UE frame by the project rule UE = (file x, -file y, file z).', 'checks': res}
json.dump(out, open(os.path.join(W, 'data', 'model-check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('JC_CHECK %d/%d' % (out['passed'], out['total']), 'tris', len(tris), per, 'extent', [round(v, 2) for v in ext], ('ERRORS\n' + '\n'.join(errors[:10])) if errors else 'ok'); sys.exit(1 if errors else 0)

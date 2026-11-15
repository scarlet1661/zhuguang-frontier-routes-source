# ART-WORLD-07 candidate-visible-sign-weight-p0 (Claude, MAIN543): four flat glyph meshes (title + three states) -> four FBX, built on the INSTALLED label's
# own FBX record (SourceData/RuntimeWorld/FBX/batch_021.fbx, node text_wpart_02322): same coordinate basis (raw metres; world UE cm =
# origin + diag(100, -100, 100) . raw, node Lcl Rotation (0, 0, 180) only), same material slot label_wpart_02322 (-> MI_label_wpart_02322),
# same layer set (normals, UVMap + SourceProjection UVs / tangents / binormals). Each file keeps only that model, its geometry and its material;
# Definitions counts are rewritten to match. Geometry: the wght instance of the installed variable font (g543_varfont.py) united non-zero and triangulated in Blender (g543_fill_bl.py, tag RES), scaled so the tallest
# line's ink is LETTER_CAP cm, lines centred, title ink centre +PITCH/2 and status ink centre -PITCH/2 above / below the common origin = the mount
# centre. UV conventions copied from the installed label: UVMap corners (0,0) (1,0) (1,1) per triangle, SourceProjection = (-raw x, raw z).
# Usage: python g543_build.py <fill.json> <wght tag, e.g. wght600> <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
GJ, RES, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-sign-weight-main543.json')); MT = CT['main']['mount']
C = np.array(MT['centreWorldCm'], float); RIGHT = np.array(MT['textRightWorld'], float); UP = np.array([0, 0, 1.0]); FRONT = np.array(MT['frontWorld'], float)
CAP, PITCH, HW, HH = MT['letterCapCm'], MT['linePitchCm'], MT['widthCm'] / 2, MT['heightCm'] / 2
AX = np.diag([100.0, -100.0, 100.0])                                                                  # import-manifest axes
TPL = os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'FBX', 'batch_021.fbx'); doc = K.read(TPL); assert K.write_bytes(doc) == doc['bytes']
G = jl(GJ); L = G['lines'][RES]; NAMES = {'Title': 'SM_W07_GreenhouseSign_Title', 'Shortage': 'SM_W07_GreenhouseSign_Shortage', 'Restoring': 'SM_W07_GreenhouseSign_Restoring', 'Recovered': 'SM_W07_GreenhouseSign_Recovered'}
ink = {k: (np.array(v['verts'])[:, 1].min(), np.array(v['verts'])[:, 1].max()) for k, v in L.items()}; SCALE = CAP / max(b - a for a, b in ink.values())
nm = lambda n: K.value(n.props[1]).split(b'\x00')[0]
objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]; ids = {K.value(o.props[0]): o for o in objs.kids}
MID = [k for k, o in ids.items() if o.name == 'Model' and nm(o) == b'text_wpart_02322'][0]
REL = [c for c in con.kids if MID in (K.value(c.props[1]), K.value(c.props[2]))]; KEEP = {MID} | {K.value(c.props[1]) for c in REL}
GID = [k for k in KEEP if ids[k].name == 'Geometry'][0]; MATID = [k for k in KEEP if ids[k].name == 'Material'][0]; assert nm(ids[MATID]) == b'label_wpart_02322'
put = lambda node, t, a: node.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
def uniq(rows):
    tab, ix = {}, []
    for r in rows: k = tuple(float(x) for x in r); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
REP = {'template': {'path': 'Starship-Unreal-Lab/SourceData/RuntimeWorld/FBX/batch_021.fbx', 'sha256': sha(TPL), 'node': 'text_wpart_02322', 'material': 'label_wpart_02322'},
       'glyphs': {'json': os.path.basename(GJ), 'font': 'NotoSansSC.ttf variable, instance %s' % RES, 'instance': G['sources'][RES], 'blender': G['blender']}, 'scaleCmPerBlenderUnit': round(SCALE, 6), 'meshes': {}}
for key, line in L.items():
    V2 = np.array(line['verts'], float)[:, :2]; T = np.array(line['tris'], int)
    a, b = ink[key]; xc = (V2[:, 0].min() + V2[:, 0].max()) / 2; zc = PITCH / 2 if key == 'Title' else -PITCH / 2
    u = (V2[:, 0] - xc) * SCALE; v = (V2[:, 1] - (a + b) / 2) * SCALE + zc                             # sign-plane coordinates, cm (u = text right, v = up)
    W = C + u[:, None] * RIGHT + v[:, None] * UP; raw = (W - C) @ np.linalg.inv(AX).T                  # world once, then raw metres about the common origin
    nraw = FRONT @ np.linalg.inv(AX).T; nraw /= np.linalg.norm(nraw)                                 # normals: same signs as the axes (diagonal)
    P = raw[T]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); flip = (cr @ nraw) < 0; T[flip] = T[flip][:, ::-1]   # raw CCW about the stored normal (as the installed label)
    P = raw[T]; area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; keep = area > 1e-12; T = T[keep]; P = raw[T]
    Vt, vi = uniq(P.reshape(-1, 3)); pvi = vi.copy(); ends = np.arange(2, len(pvi), 3); pvi[ends] = -pvi[ends] - 1
    seen, edges = set(), []
    for f in range(len(T)):
        for i in range(3):
            x, y = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); k = (min(x, y), max(x, y))
            if k not in seen: seen.add(k); edges.append(3 * f + i)
    nc = len(pvi); U0, u0i = uniq(np.tile([[0, 0], [1, 0], [1, 1]], (len(T), 1))); U1, u1i = uniq(np.c_[-P.reshape(-1, 3)[:, 0], P.reshape(-1, 3)[:, 2]])
    new = {'version': doc['version'], 'top': [], 'footId': doc['footId']}
    for n in doc['top']:
        if n.name == 'Objects': c = K.clone(n); c.kids = [K.clone(o) for o in n.kids if K.value(o.props[0]) in KEEP]; new['top'].append(c)
        elif n.name == 'Connections': c = K.clone(n); c.kids = [K.clone(x) for x in REL]; new['top'].append(c)
        elif n.name == 'Definitions':
            c = K.clone(n)
            for ot in c.kids:
                if ot.name == 'ObjectType' and K.value(ot.props[0]) in (b'Geometry', b'Model', b'Material'): ot.one('Count').props[0] = K.scalar('I', 1)
                if ot.name == 'Count': ot.props[0] = K.scalar('I', 4)                                   # GlobalSettings + Geometry + Model + Material
            new['top'].append(c)
        else: new['top'].append(K.clone(n))
    o2 = [n for n in new['top'] if n.name == 'Objects'][0]; g = [o for o in o2.kids if o.name == 'Geometry'][0]
    put(g.one('Vertices'), 'd', Vt); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', np.array(edges, np.int32))
    ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', nraw[None, :]); put(ln.one('NormalsIndex'), 'i', np.zeros(nc, np.int32))
    for lay in g.find('LayerElementUV'):
        nmu = K.value(lay.one('Name').props[0]); UU, II = (U0, u0i) if nmu == b'UVMap' else (U1, u1i); put(lay.one('UV'), 'd', UU); put(lay.one('UVIndex'), 'i', II)
    for lay in g.find('LayerElementTangent'): put(lay.one('Tangents'), 'd', np.tile([-1.0, 0, 0], (nc, 1)))
    for lay in g.find('LayerElementBinormal'): put(lay.one('Binormals'), 'd', np.tile([0, 0, 1.0], (nc, 1)))
    lm = g.one('LayerElementMaterial'); assert K.value(lm.one('MappingInformationType').props[0]) == b'AllSame'
    ren = 0
    for p, nd in K.walk(new['top']):
        for i, pr in enumerate(nd.props):
            if pr[:1] == b'S' and b'text_wpart_02322' in pr: nd.props[i] = K.string(K.value(pr).replace(b'text_wpart_02322', NAMES[key].encode())); ren += 1
    out = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', NAMES[key] + '.fbx'); open(dst, 'wb').write(out)
    # ---- read back: world bounds, plane, facing, winding, rectangle containment ----
    R = K.read(dst); g2 = [o for o in [n for n in R['top'] if n.name == 'Objects'][0].kids if o.name == 'Geometry'][0]
    Vr = K.value(g2.one('Vertices').props[0]).reshape(-1, 3); Pv = K.value(g2.one('PolygonVertexIndex').props[0]); cor = np.where(Pv < 0, -Pv - 1, Pv); Wr = C + Vr @ AX.T
    loc = np.c_[(Wr - C) @ RIGHT, (Wr - C) @ UP, (Wr - C) @ FRONT]; Tr = cor.reshape(-1, 3); Pr = Vr[Tr]; wind = np.sign(np.cross(Pr[:, 1] - Pr[:, 0], Pr[:, 2] - Pr[:, 0]) @ nraw)
    Nw = K.value(g2.one('LayerElementNormal').one('Normals').props[0]).reshape(-1, 3) @ np.sign(AX)
    REP['meshes'][key] = {'asset': NAMES[key], 'text': line['text'], 'fbx': 'fbx/%s.fbx' % NAMES[key], 'sha256': hashlib.sha256(out).hexdigest(), 'triangles': int(len(Tr)), 'vertices': int(len(Vr)),
                          'droppedDegenerate': int((~keep).sum()), 'renamedStrings': ren, 'windingAgreesWithNormal': float(wind.mean()), 'frontNormalWorld': (Nw[0] / np.linalg.norm(Nw[0])).round(6).tolist(),
                          'boundsWorldCm': [Wr.min(0).round(3).tolist(), Wr.max(0).round(3).tolist()], 'boundsSignLocalCm(u right, v up)': [loc[:, :2].min(0).round(2).tolist(), loc[:, :2].max(0).round(2).tolist()],
                          'planeOffsetFromCentreCm': [round(float(loc[:, 2].min()), 6), round(float(loc[:, 2].max()), 6)], 'insideRectangle': bool(np.all(np.abs(loc[:, 0]) <= HW) and np.all(np.abs(loc[:, 1]) <= HH)),
                          'inkHeightCm': round(float(loc[:, 1].max() - loc[:, 1].min()), 2), 'inkWidthCm': round(float(loc[:, 0].max() - loc[:, 0].min()), 2)}
REP['totalTriangles'] = sum(m['triangles'] for m in REP['meshes'].values()); assert REP['totalTriangles'] <= CT['main']['budget']['totalTrianglesMax']
assert all(m['insideRectangle'] and m['windingAgreesWithNormal'] == 1.0 for m in REP['meshes'].values())
REP['assembly'] = {'commonOriginWorldCm': C.tolist(), 'commonOriginBerthCm': (C - np.array([300000.0, -480000.0, 0])).round(3).tolist(), 'actorRotation': 'none beyond the exporter convention (same as text_wpart_02322)',
                   'axisWitness': {'raw +X': 'world +X (text runs toward raw -X = world -X = viewer right)', 'raw +Y': 'world -Y = front normal', 'raw +Z': 'world +Z (text up)'},
                   'wallGapCm': round(float(C[1] - (-477611.98437493294)) * -1, 4), 'castShadow': False, 'collision': 'none (no UCX / collision in the FBX; import with collision off)'}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, m in REP['meshes'].items(): print(k, m['triangles'], m['inkWidthCm'], m['inkHeightCm'], m['boundsSignLocalCm(u right, v up)'], m['planeOffsetFromCentreCm'], m['frontNormalWorld'], m['windingAgreesWithNormal'], m['sha256'][:8])
print('TOTAL', REP['totalTriangles'], 'scale', REP['scaleCmPerBlenderUnit'], 'gap', REP['assembly']['wallGapCm'])

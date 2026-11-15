# ART-WORLD-08 candidate-floor-p0 (Claude, MAIN556 backup): HangarFloor wpart_00426 + WarehouseFloor wpart_00643 -> 2 candidate FBX with ONLY the
# UVMap (UV0) UV / UVIndex arrays replaced. Each FBX is the part's own record in installed batch_003.fbx (Model / Geometry / Material kept, Definitions
# counts rewritten - the same standalone extraction as candidate-wall-p0). The new UV0 is world-scale: per triangle the ORIGINAL UV0 gradient
# directions are kept (so the stored UVMap tangents / binormals stay exact) and rescaled to 1 tile = TILE cm, offset by the world position, so the
# two floors tile continuously across their shared edge (y = 2400). Proof: every other record is byte-identical to a baseline extraction of the same
# record, and vertices / normals / UV1 / tangents equal batch_003. Usage: python f8_build.py <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-08-haven-hangar-main556.json'); CT = jl(CON); LAY = jl(os.path.join(HERE, 'f8_layout.json')); TILE = LAY['tileCm']
AX = np.diag([100.0, -100.0, 100.0])
def extract(part, newuv=None):
    f = part['sourceFbx']['path']; assert sha(f) == part['sourceFbx']['sha256'], f
    doc = K.read(f); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]
    nm = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode(); ids = {K.value(o.props[0]): o for o in objs.kids}
    mid = [k for k, o in ids.items() if o.name == 'Model' and nm(o) == part['id']][0]; rel = [c for c in con.kids if mid in (K.value(c.props[1]), K.value(c.props[2]))]
    keep = {mid} | {K.value(c.props[1]) for c in rel}; new = {'version': doc['version'], 'top': [], 'footId': doc['footId']}
    for nd in doc['top']:
        if nd.name == 'Objects': c = K.clone(nd); c.kids = [K.clone(x) for x in nd.kids if K.value(x.props[0]) in keep]; new['top'].append(c)
        elif nd.name == 'Connections': c = K.clone(nd); c.kids = [K.clone(x) for x in rel]; new['top'].append(c)
        elif nd.name == 'Definitions':
            c = K.clone(nd)
            for ot in c.kids:
                if ot.name == 'ObjectType' and K.value(ot.props[0]) in (b'Geometry', b'Model', b'Material'): ot.one('Count').props[0] = K.scalar('I', 1)
                if ot.name == 'Count': ot.props[0] = K.scalar('I', 4)
            new['top'].append(c)
        else: new['top'].append(K.clone(nd))
    g = [x for x in [nd for nd in new['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    return new, g, [ids[k] for k in keep if ids[k].name == 'Geometry'][0]
def uvmap(g): return [L for L in g.find('LayerElementUV') if K.value(L.one('Name').props[0]) == b'UVMap'][0]
REP = {'schema': 'f8-build/1', 'contract': sha(CON), 'layout': sha(os.path.join(HERE, 'f8_layout.json')), 'tileCm': TILE, 'parts': {}}; rt, ru, ro = [], [], []
for part in CT['backup']['parts']:
    pid = part['id']; o = np.array(part['origin']); base, g, g0 = extract(part)
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); assert (PVI[2::3] < 0).all() and len(PVI) % 3 == 0
    L = uvmap(g); UV = K.value(L.one('UV').props[0]).reshape(-1, 2); UI = K.value(L.one('UVIndex').props[0]); assert len(UI) == len(cor)
    W = o + V[cor] @ AX.T; newc = np.zeros((len(cor), 2)); dirs = []
    for t in range(len(cor) // 3):
        P = W[3 * t:3 * t + 3]; U = UV[UI[3 * t:3 * t + 3]]; e1, e2 = P[1] - P[0], P[2] - P[0]; n = np.cross(e1, e2); n /= np.linalg.norm(n)
        A = np.array([e1, e2, n]); G = np.linalg.solve(A, np.array([U[1] - U[0], U[2] - U[0], [0, 0]]))       # rows of G.T = world gradients of u and v
        du, dv = G[:, 0] / np.linalg.norm(G[:, 0]), G[:, 1] / np.linalg.norm(G[:, 1]); dirs.append((du.round(6).tolist(), dv.round(6).tolist()))
        newc[3 * t:3 * t + 3] = np.c_[P @ du, P @ dv] / TILE
    tab, ix = {}, []
    for r in newc.round(9): ix.append(tab.setdefault((float(r[0]), float(r[1])), len(tab)))
    cand, gc, _ = extract(part); Lc = uvmap(gc); Lc.one('UV').props[0] = K.array('d', np.array(list(tab.keys())).reshape(-1)); Lc.one('UVIndex').props[0] = K.array('i', np.array(ix, np.int32))
    data = K.write_bytes(cand); dst = os.path.join(OUT, 'fbx', 'batch_003_%s.fbx' % pid); open(dst, 'wb').write(data)
    A1 = dict(K.walk(K.read(dst)['top'])); A0 = dict(K.walk(base['top'])); assert A1.keys() == A0.keys()
    diff = sorted(p for p in A0 if A0[p].props != A1[p].props); assert all('LayerElementUV[0]/UV' in p for p in diff), diff
    g2 = [x for x in [nd for nd in K.read(dst)['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    same0 = {k: bool(np.array_equal(K.value(g0.one(k).props[0]), K.value(g2.one(k).props[0]))) for k in ('Vertices', 'PolygonVertexIndex', 'Edges')}
    for kind, key in (('LayerElementNormal', 'Normals'), ('LayerElementTangent', 'Tangents'), ('LayerElementBinormal', 'Binormals'), ('LayerElementUV', 'UV')):
        for i, (a, b) in enumerate(zip(g0.find(kind), g2.find(kind))):
            nmL = K.value(a.one('Name').props[0]).decode() if a.one('Name') is not None else str(i)
            if not (kind == 'LayerElementUV' and nmL == 'UVMap'): same0['%s/%s' % (kind, nmL)] = bool(np.array_equal(K.value(a.one(key).props[0]), K.value(b.one(key).props[0])))
    assert all(same0.values()), same0
    top = [t for t in range(len(cor) // 3) if np.allclose(W[3 * t:3 * t + 3, 2], part['boundsMax'][2], atol=1e-3)]; assert len(top) == 2, top     # the walkable face
    REP['parts'][pid] = {'fbx': 'fbx/batch_003_%s.fbx' % pid, 'sha256': hashlib.sha256(data).hexdigest(), 'sourceFbx': part['sourceFbx'], 'nativeAsset': part['nativeAsset'], 'node': pid, 'triangles': len(cor) // 3, 'trianglesAfter': len(cor) // 3, 'role': part['role'],
                         'changedRecords': diff, 'equalToBatch003': same0, 'topFaceTriangles': top, 'topFaceUvDirsWorld': [dirs[t] for t in top],
                         'uv0RangeTop': [newc[[3 * t + k for t in top for k in range(3)]].min(0).round(4).tolist(), newc[[3 * t + k for t in top for k in range(3)]].max(0).round(4).tolist()]}
    rt.append(W.reshape(-1, 3, 3)); ru.append(newc.reshape(-1, 3, 2)); ro += [pid] * (len(cor) // 3)
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(rt), uv=np.concatenate(ru), owner=np.array(ro))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['parts'].items(): print(k, v['triangles'], 'changed', v['changedRecords'], 'top', v['topFaceTriangles'], v['topFaceUvDirsWorld'][0], v['uv0RangeTop'])

# ART-SHIP-C03 candidate-p7-exterior-material (Claude, MAIN465): read the three locked source FBX raw (k6_fbxio) and report the layer
# layout, counts and per-slot surface area, so the UV0 / texture plan is sized from the real files. Read-only.
import sys, os, json, hashlib
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k6_fbxio as K
SHIP = r"C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-C03-playable-v1"
SRC = {'SM_C03_Hull': SHIP + r"\candidate-p4-windshield\fbx\SM_C03_Hull.fbx", 'SM_C03_CargoDoor_Fore': SHIP + r"\staging-p0\fbx\SM_C03_CargoDoor_Fore.fbx", 'SM_C03_CargoDoor_Aft': SHIP + r"\staging-p0\fbx\SM_C03_CargoDoor_Aft.fbx"}
def geo_of(doc):
    objs = [n for n in doc['top'] if n.name == 'Objects'][0]; g = objs.find('Geometry'); assert len(g) == 1; return objs, g[0]
out = {}
for name, path in SRC.items():
    doc = K.read(path); objs, g = geo_of(doc); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; corner = np.where(PVI < 0, -PVI - 1, PVI)
    layers = {}
    for k in g.kids:
        if k.name.startswith('LayerElement'):
            d = {c.name: (K.value(c.props[0]) if c.props else None) for c in k.kids}
            layers.setdefault(k.name, []).append({kk: (vv.decode() if isinstance(vv, bytes) else (list(vv.shape) if hasattr(vv, 'shape') else vv)) for kk, vv in d.items()})
    mat = [k for k in g.kids if k.name == 'LayerElementMaterial'][0]; mi = K.value(mat.one('Materials').props[0])
    area = {}
    for p, (s, e) in enumerate(zip(starts, ends)):
        idx = corner[s:e + 1]; P = V[idx]; a = 0.0
        for i in range(1, len(idx) - 1): a += 0.5 * np.linalg.norm(np.cross(P[i] - P[0], P[i + 1] - P[0]))
        m = int(mi[p] if len(mi) > 1 else mi[0]); area[m] = area.get(m, 0.0) + a
    mats = [n.props[1].split(b'\x00')[0].decode() for n in objs.find('Material')]
    conns = [n for n in doc['top'] if n.name == 'Connections'][0]
    out[name] = {'sha256': hashlib.sha256(doc['bytes']).hexdigest(), 'version': doc['version'], 'vertices': len(V), 'polygons': len(ends), 'corners': len(PVI),
                 'polySizes': {int(k): int(v) for k, v in zip(*np.unique(ends - starts + 1, return_counts=True))}, 'materialsInObjects': mats,
                 'materialLayer': {c.name: (K.value(c.props[0]).decode() if chr(c.props[0][0]) in 'SR' else len(K.value(c.props[0])) if chr(c.props[0][0]) in 'il' else K.value(c.props[0])) for c in mat.kids},
                 'areaM2BySlotIndex': {k: round(v / 1e4, 2) for k, v in sorted(area.items())}, 'bboxRaw': [V.min(0).round(2).tolist(), V.max(0).round(2).tolist()],
                 'layers': layers, 'geometryKids': [k.name for k in g.kids]}
print(json.dumps(out, indent=1, ensure_ascii=False, default=str))

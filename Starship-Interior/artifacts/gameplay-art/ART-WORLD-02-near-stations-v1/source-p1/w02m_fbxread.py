# ART-WORLD-02 P1 (Claude): raw FBX read-back (float64, no Blender) on top of fbx_raw.py (copied unchanged from the robot P1 kit; the
# parser of ART-GP-005-precision-main161 coplanar_raw.py, the reading Codex uses). Material slots are taken in connection order (the
# FBX slot order), polygon materials from LayerElementMaterial.
import numpy as np
import fbx_raw as FR


def read(path):
    top = FR.parse_fbx(path); objs = FR.find(top, 'Objects')[0][2]; gs = FR.props70(FR.find(top, 'GlobalSettings')[0])
    models = FR.find(objs, 'Model'); conns = [c[1] for c in FR.find(FR.find(top, 'Connections')[0][2], 'C')]
    names = [m[1][1].split(b'\x00')[0].decode() for m in models]
    meshes = [m for m in models if m[1][2] == b'Mesh']
    assert len(meshes) == 1, (path, names)
    mid = meshes[0][1][0]; kids = [c[1] for c in conns if c[2] == mid]
    mats = {m[1][0]: m[1][1].split(b'\x00')[0].decode() for m in FR.find(objs, 'Material')}
    geo = [g for g in FR.find(objs, 'Geometry') if g[1][0] in kids][0]
    V = np.array(FR.find(geo[2], 'Vertices')[0][1][0], float).reshape(-1, 3); I = np.array(FR.find(geo[2], 'PolygonVertexIndex')[0][1][0], np.int64)
    ends = np.nonzero(I < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; sizes = ends - starts + 1
    Ix = np.where(I < 0, -I - 1, I); tris = Ix[np.add.outer(starts, np.arange(3))] if np.all(sizes == 3) else None
    lm = FR.find(geo[2], 'LayerElementMaterial'); pm = np.array(FR.find(lm[0][2], 'Materials')[0][1][0], np.int64) if lm else None
    nl = FR.find(geo[2], 'LayerElementNormal'); ul = FR.find(geo[2], 'LayerElementUV'); tl = FR.find(geo[2], 'LayerElementTangent')
    return {'unitScale': gs.get('UnitScaleFactor', [None])[-1], 'axes': {k: gs.get(k, [None])[-1] for k in ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign')},
            'models': names, 'lcl': {k: list(v[-3:]) for k, v in FR.props70(meshes[0]).items() if k.startswith('Lcl')},
            'materials': [mats[k] for k in kids if k in mats], 'V': V, 'tris': tris, 'polySizes': sizes, 'polyMaterial': pm,
            'normalLayers': len(nl), 'uvLayers': [FR.find(L[2], 'Name')[0][1][0].decode() for L in ul], 'tangentLayers': len(tl)}

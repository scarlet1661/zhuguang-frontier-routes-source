# ART-WORLD-05 (Claude, MAIN426): direct triangle read of one FBX model (Vertices / PolygonVertexIndex, materials, node and global settings) on top of the
# frozen fbx_raw parser. It does not use fbx_raw.model_mesh, which insists on per-corner normals (smooth pieces are written per vertex).
import os
import numpy as np
import fbx_raw


def read(path):
    name = os.path.splitext(os.path.basename(path))[0]; top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]
    mods = [x for x in fbx_raw.find(objs, 'Model') if x[1][1].split(b'\x00')[0].decode() == name]; assert len(mods) == 1, (path, len(mods))
    conns = [c[1] for c in fbx_raw.find(fbx_raw.find(top, 'Connections')[0][2], 'C')]; kids = {c[1] for c in conns if c[2] == mods[0][1][0]}; geo = [g for g in fbx_raw.find(objs, 'Geometry') if g[1][0] in kids][0]
    V = np.array(fbx_raw.find(geo[2], 'Vertices')[0][1][0], float).reshape(-1, 3); ii = np.array(fbx_raw.find(geo[2], 'PolygonVertexIndex')[0][1][0]).reshape(-1, 3)
    assert (ii[:, 2] < 0).all() and (ii[:, :2] >= 0).all(), ('not triangles', path); F = ii.copy(); F[:, 2] = -F[:, 2] - 1; gs = fbx_raw.props70(fbx_raw.find(top, 'GlobalSettings')[0]); lcl = fbx_raw.props70(mods[0])
    return {'V': V, 'F': F, 'localUe': V[:, [1, 0, 2]][F], 'materials': [x[1][1].split(b'\x00')[0].decode() for x in fbx_raw.find(objs, 'Material') if x[1][0] in kids], 'unitScaleFactor': gs['UnitScaleFactor'][0],
            'lclRotation': [round(x, 6) for x in lcl.get('Lcl Rotation', [0, 0, 0])], 'axes': [gs['CoordAxis'][0], gs['CoordAxisSign'][0], gs['FrontAxis'][0], gs['FrontAxisSign'][0], gs['UpAxis'][0], gs['UpAxisSign'][0]]}


def place(T, e):
    M = np.array([e['xAxisUe'], e['yAxisUe'], e['zAxisUe']], float).T; return np.array(e['locationUeCm'], float) + e.get('scale', 1.0) * (T @ M.T)

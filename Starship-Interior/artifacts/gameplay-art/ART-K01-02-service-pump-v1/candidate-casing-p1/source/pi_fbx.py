# pump casing p1 helpers: list FBX models with their Lcl transform / UnitScaleFactor and raw vertex extents
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fbx_raw import parse_fbx, find, props70, model_mesh
def models(path):
    top = parse_fbx(path); objs = find(top, 'Objects')[0][2]; gs = props70(find(top, 'GlobalSettings')[0])
    out = []
    for m in find(objs, 'Model'):
        nm = m[1][1].split(b'\x00')[0].decode(); kind = m[1][2]
        if kind != b'Mesh': continue
        mm = model_mesh(path, nm); V = np.array(mm['vertices'], float)
        out.append({'name': nm, 'lcl': {k: v for k, v in mm['lcl'].items() if k.startswith('Lcl')}, 'nv': len(V), 'npoly': len(mm['polygons']),
                    'min': V.min(0).round(4).tolist(), 'max': V.max(0).round(4).tolist(), 'materials': mm['materials'], 'uv': list(mm['uvs'].keys())})
    return {'unitScale': gs.get('UnitScaleFactor'), 'axes': {k: gs.get(k) for k in ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign')}, 'models': out}
if __name__ == '__main__':
    for p in sys.argv[1:]:
        print('==', os.path.basename(p)); print(json.dumps(models(p), indent=1, default=str)[:3000])

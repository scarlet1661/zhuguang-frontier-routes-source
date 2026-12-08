"""Export the selected MAIN913 linkage and MAIN914 foot in ship-local centimetres."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832.model import build as io
# The older geometry scripts each have a local module named model.
sys.modules.pop('model', None)
from K01Stance913 import sample

OUT = sample.OUT.parent / HERE.name
OUT.mkdir(exist_ok=True)
io.HERE = HERE / 'model'
io.HERE.mkdir(exist_ok=True)
io.ASSET = '/Game/K01ForeGear915'
slots = [('BoxPaint','Sage'), ('Metal','SkirtMetal'), ('Frame','Graphite'), ('Sole','Graphite')]
parts = sample.build()
with np.load(sample.OUT.parent / 'K01FootCasting914/shoe.npz') as foot:
    parts['Shoe'] = foot['Shoe'], foot['Shoe_slots']
rows = {}
for name, (tris, indices) in parts.items():
    if name.startswith('Door'):
        continue
    used = sorted(set(indices.tolist()))
    shape = io.Surface()
    keep = []
    for tri, slot in zip(tris, indices, strict=True):
        normal = np.cross(tri[1]-tri[0], tri[2]-tri[0])
        if np.linalg.norm(normal) > 1e-7:
            io.stern.facet(shape, tri, normal, used.index(slot))
            keep.append(tri)
    key = 'SM_K01_Box_' + name
    io.ORIGINS[key] = np.zeros(3)
    materials = {slots[i][0]:'/Game/K01ShellMatch830/Materials/MI_K01_'+slots[i][1] for i in used}
    tag = hashlib.sha256(tris.tobytes()+indices.tobytes()).hexdigest()
    rows[key] = io.register(key, shape, materials, ['UVMap','UV1'], tag, {'sourcePivotCm':[0.,0.,0.]})
    raw = io.source.batch_models(io.HERE/(key+'.fbx'), {key})[key]
    imported = (raw['V']*[100,-100,100])[raw['corners'][io.source.triangles(raw)]]
    assert len(imported) == len(keep) == rows[key]['triangles']
    a,b = [np.unique(np.asarray(v).reshape(-1,3),axis=0) for v in (keep,imported)]
    for origin, target in ((a,b),(b,a)):
        tree = KDTree(len(target))
        for i,point in enumerate(target):
            tree.insert(point,i)
        tree.balance()
        assert max(tree.find(p)[2] for p in origin) < .003
assert len(rows)==8
(io.HERE/'manifest.json').write_text(json.dumps(dict(parts=rows),indent=2))
poses = {i:{key:dict(loc=p.tolist(), forward=r[:,0].tolist(), up=r[:,2].tolist())
            for key,(r,p) in sample.motion(i/50).items()} for i in range(51)}
(OUT/'poses.json').write_text(json.dumps(poses))
print('FBX', {key:row['triangles'] for key,row in rows.items()},flush=True)

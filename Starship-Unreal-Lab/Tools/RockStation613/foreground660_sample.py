"""Feather the normals at five vertices along the measured mine foreground seam."""
from pathlib import Path
import sys
import numpy as np

lab = Path(__file__).resolve().parents[2]
out = lab / 'Automation/Evidence/Foreground660'
sys.path.insert(0, str(lab / 'Tools/Outer561'))
from review import k, arr, unpack, fp, read, write, sha

edges = [(14067, 14068), (25, 26), (167, 168), (309, 310)]


def sculpt():
    reference = read(out.parent / 'Rim621/admission.json')
    src = Path(reference['fbx'])
    assert sha(src) == reference['fbxSHA'] == read(out / 'edges.json')['meshSHA']
    mesh = unpack(src)
    control = mesh['indices']
    normals = mesh['normals']
    doc = k.read(src)
    geom = next(n for n in doc['top'] if n.name == 'Objects').one('Geometry')
    layer = geom.one('LayerElementNormal')
    direct = list(arr(layer, 'Normals').reshape(-1, 3))
    index = arr(layer, 'NormalsIndex').reshape(-1, 3).copy()
    common = [set(control[a]) & set(control[b]) for a, b in edges]
    interior = set.union(*(a & b for a, b in zip(common, common[1:])))
    vertices = set.union(*common)
    assert len(vertices) == 5 and len(interior) == 3
    mask = np.zeros(control.shape, dtype=bool)
    for v in sorted(vertices):
        sides = []
        for pair, ends in zip(edges, common):
            if v in ends:
                sides.extend(normals[t, list(control[t]).index(v)] for t in pair)
        direction = np.mean(sides, axis=0)
        direction /= np.linalg.norm(direction)
        weight = .90 if v in interior else .65
        for t, corner in zip(*np.where((control == v) & (mesh['slots'][:, None] == 0))):
            n = normals[t, corner]
            if not any(np.allclose(n, side, atol=1e-6, rtol=0) for side in sides):
                continue
            adjusted = (1 - weight) * n + weight * direction
            index[t, corner] = len(direct)
            direct.append(adjusted / np.linalg.norm(adjusted))
            mask[t, corner] = True
    for name, array in [('Normals', direct), ('NormalsIndex', index)]:
        prop = layer.one(name).props
        prop[0] = k.array(chr(prop[0][0]), np.asarray(array))
    fbx = out / 'SM_MineRock_Foreground.fbx'
    data = k.write_bytes(doc)
    if fbx.exists():
        assert fbx.read_bytes() == data
    else:
        fbx.write_bytes(data)
    new = unpack(fbx)
    assert fp(new['objects'], ('Normals', 'NormalsIndex')) == fp(mesh['objects'], ('Normals', 'NormalsIndex'))
    assert np.array_equal(new['normals'][~mask], normals[~mask])
    angles = []
    for (a,b), ends in zip(edges, common):
        def split(ns, v):
            left, right = [ns[t, list(control[t]).index(v)] for t in (a,b)]
            return float(np.degrees(np.arccos(np.clip(left @ right / (np.linalg.norm(left)*np.linalg.norm(right)), -1, 1))))
        angles.append(dict(faces=[a,b], before=[split(normals,v) for v in sorted(ends)],
                           after=[split(new['normals'],v) for v in sorted(ends)]))
    assert all(max(row['after']) < 14 for row in angles)
    write(out / 'admission.json', dict(fbx=str(fbx), fbxSHA=sha(fbx), original=reference['asset'],
        asset='/Game/Inspection660/SM_MineRock_Foreground', slots=mesh['names'], counts=reference['counts'],
        sourceSHA=sha(src), changedCorners=int(mask.sum()), changedFaces=int(mask.any(axis=1).sum()), edges=angles))


if __name__ == '__main__':
    sculpt()

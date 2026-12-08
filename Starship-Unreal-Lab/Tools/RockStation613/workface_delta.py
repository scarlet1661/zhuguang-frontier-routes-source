"""Verify the untouched surface and the seam around a MAIN624 quarry revision."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from launch_channel import unpack, game


def corners(points):
    # Round stored cm to a micron; UVs and directions below to 1e-7.
    return [tuple(v) for v in np.round(points, 4)]


def face_key(m, i):
    attrs = np.concatenate((np.round(m['tris'][i],4), np.round(m['uv'][i],7),
                            np.round(m['normals'][i],7)),axis=1)
    a,b,c = map(tuple,attrs)
    return int(m['slots'][i]),min((a,b,c),(b,c,a),(c,a,b))


def boundary(m, indices):
    counts = Counter()
    for i in indices:
        a,b,c = corners(m['tris'][i])
        for u,v in ((a,b),(b,c),(c,a)):
            counts[u,v] += 1
    return counts-Counter({(v,u):n for (u,v),n in counts.items()})


def verify(source, candidate, selected):
    if source['names'] != candidate['names']:
        raise ValueError('Material slot names or order changed')
    fixed = Counter(face_key(source,i) for i in range(len(source['tris'])) if i not in selected)
    patch = []
    for i in range(len(candidate['tris'])):
        key = face_key(candidate,i)
        if fixed[key]:
            fixed[key] -= 1
        else:
            patch.append(i)
    if fixed.total():
        raise ValueError(f'{fixed.total()} protected faces missing or changed (position, winding, UV0, normals or slot)')
    if boundary(source,selected) != boundary(candidate,patch):
        raise ValueError('Patch perimeter changed or an open seam appeared')
    return dict(protectedFaces=len(source['tris'])-len(selected),oldPatchFaces=len(selected),
                newPatchFaces=len(patch),orientedBoundaryEdges=boundary(candidate,patch).total())


def inputs():
    root = game.lab/'Automation/Evidence/Mouth624'
    contract = game.read(game.lab/'Docs/ArtContracts/ART-WORLD-14-berth-workface-main624.json')
    p = game.lab.parent/contract['startingFBX']['path']
    assert game.digest(p)==contract['startingFBX']['sha256']
    selection = root/'workface-source.json'
    assert game.digest(selection)==contract['faceSelection']['sha256']
    return unpack(p),{r['faceInClearBlockout'] for r in game.read(selection)['faces']}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fbx',type=Path)
    args=parser.parse_args()
    base,selection=inputs()
    print(verify(base,unpack(args.fbx),selection))

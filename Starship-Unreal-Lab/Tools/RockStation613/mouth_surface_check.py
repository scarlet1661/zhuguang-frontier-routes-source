"""Check a supplied mouth FBX against MAIN622's cleared wall and installed UV scale."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from candidate_review import game
from launch_channel import unpack


def read_obj(path):
    vertices, faces = [], []
    for line in path.read_text('ascii').splitlines():
        words = line.split()
        if words and words[0]=='v':
            vertices.append([float(x) for x in words[1:]])
        elif words and words[0]=='f':
            faces.append([int(x)-1 for x in words[1:]])
    return np.array(vertices),np.array(faces)


def oriented_faces(indices):
    # Cyclically changing the first corner is harmless. Reversing a face is not.
    return Counter(tuple(np.roll(face,-face.argmin())) for face in indices)


def check(vertices, faces, model, materials):
    points = model['tris'][:,[0,2,1]][:,:,[1,0,2]]/100
    uv = model['uv'][:,[0,2,1]]
    slots = model['slots']
    assert model['names']==[m['slot'] for m in materials], 'Unexpected material slots/order'
    assert set(slots)=={0,1}, 'Both natural and worked faces must be present'
    assert points.shape==(len(faces),3,3), 'Changed triangle count'
    # 0.1 mm allows the FBX coordinate precision at the scale of the station.
    reference,ref_index = np.unique(vertices,axis=0,return_inverse=True)
    unique,back = np.unique(points.reshape(-1,3),axis=0,return_inverse=True)
    distances = np.empty(len(unique))
    ids = np.empty(len(unique),dtype=int)
    for i,point in enumerate(unique):
        lo,hi = np.searchsorted(reference[:,0],point[0]+np.array([-.000101,.000101]))
        assert lo<hi, 'Vertex moved relative to the cleared wall'
        delta = np.linalg.norm(reference[lo:hi]-point,axis=1)
        ids[i] = lo+delta.argmin()
        distances[i] = delta.min()
    assert distances.max()<=.0001, 'Vertex moved relative to the cleared wall'
    assert oriented_faces(ref_index[faces])==oriented_faces(ids[back].reshape(-1,3)), 'Changed triangle, missing face or reversed winding'
    normals = np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
    assert np.all(np.linalg.norm(normals,axis=1)>0), 'Degenerate triangle'
    dominant = np.max(abs(normals),axis=1)
    errors = np.full(len(faces),np.inf)
    for slot,m in enumerate(materials):
        for axis,pair in enumerate(((1,2),(0,2),(0,1))):
            # At exactly 45 degrees, the cm export can swap two equally
            # dominant axes. Both box projections are valid at that tie.
            ix = (slots==slot)&np.isclose(abs(normals[:,axis]),dominant,rtol=1e-10,atol=0)
            if not ix.any():
                continue
            expected = points[ix][:,:,pair]/m['metresPerUv']
            difference = uv[ix]-expected
            if slot==1:
                # The installed cut material wraps. Whole-tile offsets must
                # apply to all three corners of a face together.
                difference -= np.rint(difference[:,:1,:])
            errors[ix] = np.minimum(errors[ix],np.max(abs(difference),axis=(1,2)))
    assert np.isfinite(errors).all() and errors.max()<=1e-5, 'UV orientation, scale or offset changed'
    return dict(triangles=len(faces),perSlot=np.bincount(slots).tolist(),maximumCornerErrorM=float(distances.max()),
                maximumUvError=float(errors.max()))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fbx',type=Path)
    args=parser.parse_args()
    contract=game.read(game.lab/'Docs/ArtContracts/ART-WORLD-14-mine-mouth-surface-main622.json')
    source=game.lab.parent/contract['inputGeometry']['path']
    assert game.digest(source)==contract['inputGeometry']['sha256']
    vertices,faces=read_obj(source)
    assert len(faces)==contract['required']['triangles']
    print(check(vertices,faces,unpack(args.fbx),contract['required']['materials']))

"""Check a full crusher replacement FBX against the released east-casing scope before import."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from left_face699 import evidence, read, unpack
from left_face_protected700 import signature


def asset_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(reference, candidate):
    original=unpack(reference)
    proposed=unpack(candidate)
    raw=original['tris']
    # Source coordinates in centimetres. Station +X corresponds to FBX +Y.
    body=raw[112:156]
    editable=set((112+np.flatnonzero(np.all(body[:,:,1]==1250,axis=1))).tolist())
    assert editable==set(range(146,156))
    lo=body.min((0,1))
    hi=body.max((0,1))
    candidate_set=Counter(signature(proposed,i) for i in range(len(proposed['tris'])))
    seen=candidate_set.copy()
    missing=[]
    for i in range(len(raw)):
        if i in editable:
            continue
        key=signature(original,i)
        if seen[key]:seen[key]-=1
        else:missing.append(i)
    for i in sorted(editable):
        key=signature(original,i)
        if seen[key]:seen[key]-=1
    extras=[(np.array(k[0]),n) for k,n in seen.items() if n]
    outside=sum(n for tri,n in extras if np.any(tri<lo-1e-5) or np.any(tri>hi+1e-5))
    original_set=Counter(signature(original,i) for i in range(len(raw)))
    same_slots=original['names']==proposed['names']
    same_bounds=np.allclose(raw.min((0,1)),proposed['tris'].min((0,1)),rtol=0,atol=1e-5) and np.allclose(raw.max((0,1)),proposed['tris'].max((0,1)),rtol=0,atol=1e-5)
    return dict(referenceSHA=asset_hash(reference),candidateSHA=asset_hash(candidate),originalTriangles=len(raw),
                editableSourceFaces=sorted(editable),protectedTriangles=len(raw)-len(editable),
                candidateTriangles=len(proposed['tris']),missingProtected=missing,outsideBody=outside,
                materialNames=proposed['names'],sameSlotOrder=same_slots,sameLocalBounds=bool(same_bounds),
                hasChanges=original_set!=candidate_set,withinCheckedScope=not missing and not outside and same_slots and bool(same_bounds),
                scope='Local mesh corners, winding, UV0, per-corner normals, material slots and local bounds. Visual legibility, node transforms, collisions and opening travel are separate.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    args=parser.parse_args()
    receipt=read(evidence/'Surface577/connections/main-review.json')['parts'][1]
    source=Path(receipt['source'])
    assert asset_hash(source)==receipt['sourceSHA']
    result=compare(source,args.candidate)
    print(json.dumps(result))
    raise SystemExit(0 if result['withinCheckedScope'] and result['hasChanges'] else 1)

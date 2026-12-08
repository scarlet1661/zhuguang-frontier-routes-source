"""Independent P18 retained-face and engine-exit checks, reusable by the hull increment."""
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
sys.path[:0]=[str(L/'Tools/Detail509'),str(L/'Tools')]
import check_candidate as r
import numpy as np
from Session370.capture import read,write,sha

def main():
    contract=read(L/'Docs/ArtContracts/ART-SHIP-C03-hull-nozzles-main511.json')
    pkg=P/'candidate-p18-hull-nozzles';dst=pkg/'fbx/SM_C03_Hull.fbx'
    assert sha(dst)=='217116b5e8bf6bb92b3f1a22363b97d7180f6d1ec0a44e5005dcb9e8cc136093'
    src=Path(contract['source']['path']);partmap=Path(contract['partMap']['path'])
    assert sha(src)==contract['source']['sha256'] and sha(partmap)==contract['partMap']['sha256']
    old=r.load_mesh(src);new=r.load_mesh(dst)
    edited={'nose_cap','tail_cap','nozzle_lip_left','nozzle_left','nozzle_lip_right','nozzle_right','aux_exhaust'}
    offset=0;protected=[];original={}
    for part in read(partmap)['hullPieces']:
        faces=old['faces'][offset:offset+len(part['F'])];offset+=len(part['F'])
        if part['name'] in edited:original[part['name']]=faces
        else:protected+=faces
    assert offset==len(old['faces']) and len(protected)==1967 and set(original)==edited
    remaining=Counter(map(r.signature,protected));ordered=[]
    for f in new['faces']:
        key=r.signature(f)
        if remaining[key]:remaining[key]-=1;ordered.append(key)
    assert not sum(remaining.values()) and ordered==list(map(r.signature,protected))
    assert all(old[k]==new[k] for k in ('slots','uvNames','transforms','globalSettings'))
    tri=lambda m:sum(len(f['position'])-2 for f in m['faces'])
    assert tri(old)==4250 and tri(new)==5456
    m=read(pkg/'data/part-map.json'); outlets={}
    for side,y in (('left',-387),('right',387)):
        name='nozzle_'+side; row=m['rebuiltPieces'][name]['new']; start=row['faceStart'];count=row['faceCount']
        faces=new['faces'][start:start+count]
        assert faces and all(f['slot']=='mat_0003' for f in faces)
        points=np.vstack([f['position'] for f in faces]);before=np.vstack([f['position'] for f in original[name]])
        radial=np.linalg.norm(points[:,1:]-[y,79.67],axis=1)
        assert points[:,0].min()>=-1685-1e-5 and radial.max()<=56+1e-4
        ring=points[(abs(points[:,0]+1685)<1e-5)&(radial>55.99)]
        ringBefore=before[abs(before[:,0]+1685)<1e-5]
        key=lambda a:{tuple(p) for p in np.round(a,6)}
        assert key(ring)==key(ringBefore) and len(key(ring))==16
        coreRange=m['rebuiltPieces'][name]['partFaces']['core'];core=new['faces'][coreRange[0]:coreRange[1]+1]
        cp=np.vstack([f['position'] for f in core]);assert np.all(abs(cp[:,0]+1646)<1e-5)
        outlets[side]=dict(outerExitVertices=16,unchanged=True,coreDepthCm=39,maximumRadiusCm=float(radial.max()),minimumX=float(points[:,0].min()))
    result=dict(passed=True,packageSHA256SUMS=sha(pkg/'SHA256SUMS.txt'),sourceSHA256=sha(src),candidateSHA256=sha(dst),
        protectedFaces=1967,orderedCornerAttributesUnchanged=True,transformsAndSlotsUnchanged=True,
        trianglesBefore=4250,trianglesAfter=5456,netTriangles=1206,totalWithP16P17=4250,outlets=outlets,
        scope='Independent original P4 part boundaries applied to installed P7 FBX; ordered preserved corners, UVs, normals, slots, exact exit ring and recessed core. No GPU/native acceptance, no all-angle visibility claim.',
        unrealVerified=False,gpuVerified=False,installed=False)
    write(L/'Automation/Evidence/Detail512/p18-baseline-review.json',result)
    print('P18 baseline: 1967 protected faces and both exact exit rings passed; retained for P18r1 comparison.')

if __name__=='__main__':main()

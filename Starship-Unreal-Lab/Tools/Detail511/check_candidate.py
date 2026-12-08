"""P17 incremental review: protect all P16 faces except the six approved old pieces."""
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
sys.path.insert(0,str(L/'Tools/Detail509'));sys.path.insert(0,str(L/'Tools'))
import check_candidate as reader
import numpy as np
from verify_preparation import ray_hit
from Session370.capture import read,write,sha

def main():
    contract=read(L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-detail-main510.json')
    path=P/'candidate-p17-cockpit-detail/fbx/SM_C03_Interior.fbx'
    assert sha(path)=='19090ea956bc5681afa5b59f3d2c683a004da9ba939f18bcd00a17e0efd3a363'
    assert sha(Path(contract['source']['path']))==contract['source']['sha256']
    _,b,p8=reader.sources();p8=p8['SM_C03_Interior']
    old=reader.load_mesh(Path(contract['source']['path']));new=reader.load_mesh(path)
    parts=b['meshInventory']['SM_C03_Interior']['parts']
    allowed=Counter();screens=[]
    for part in parts:
        i=part['originalFaceStart'];faces=p8['faces'][i:i+part['originalFaceCount']]
        if part['name'] in contract['editablePieces']:allowed.update(map(reader.signature,faces))
        if part['name'] in contract['screenProtection']['pieces']:screens.append(faces)
    assert sum(allowed.values())==33
    protected=[]
    for f in old['faces']:
        key=reader.signature(f)
        if allowed[key]:allowed[key]-=1
        else:protected.append(f)
    assert sum(allowed.values())==0 and len(protected)==2635
    remaining=Counter(map(reader.signature,protected));changed=[];ordered=[]
    for f in new['faces']:
        key=reader.signature(f)
        if remaining[key]:remaining[key]-=1;ordered.append(key)
        else:changed.append(f)
    assert not sum(remaining.values()) and ordered==list(map(reader.signature,protected))
    assert all(old[k]==new[k] for k in ('slots','uvNames','transforms','globalSettings'))
    assert sum(f['slot']=='mat_0003' for f in new['faces'])==18
    tri=lambda m:sum(len(f['position'])-2 for f in m['faces'])
    assert tri(old)==5178 and tri(new)==5430 and tri(new)-tri(old)<=3000
    tris=np.array([[f['position'][0],f['position'][i],f['position'][i+1]] for f in changed for i in range(1,len(f['position'])-1)])
    eye=np.array([842.,0,220]);samples=0
    for faces in screens:
        def area(f):
            q=f['position'];return sum(np.linalg.norm(np.cross(q[i]-q[0],q[i+1]-q[0]))*.5 for i in range(1,len(q)-1))
        largest=max(area(f) for f in faces)
        front=min([f for f in faces if area(f)>largest*.99],key=lambda f:np.linalg.norm(f['position'].mean(0)-eye))['position']
        assert len(front)==4
        for u in np.linspace(.02,.98,7):
            for v in np.linspace(.02,.98,5):
                point=(1-u)*(1-v)*front[0]+u*(1-v)*front[1]+u*v*front[2]+(1-u)*v*front[3]
                direction=point-eye;distance=np.linalg.norm(direction)
                _,hit=ray_hit(tris,eye,direction/distance)
                assert hit>distance-.05,(point,hit,distance)
                samples+=1
    write(L/'Automation/Evidence/Detail511/cpu-review.json',dict(passed=True,
        sourceSHA256=contract['source']['sha256'],candidateSHA256=sha(path),protectedFaces=2635,
        protectedOrderAndCornerAttributes=True,sharedScreenFaces=18,screenSightSamples=samples,
        trianglesBefore=tri(old),trianglesAfter=tri(new),netTriangles=252,totalWithP16=3044,
        scope='Independent per-corner P16 protection and ordered face comparison; finite screen sightlines through rebuilt triangles. Native materials/normal views still pending.',
        unrealVerified=False,gpuVerified=False,installed=False))
    print('P17 incremental CPU: 2635 protected faces, 18 screen faces and 105 sightlines passed; +252 triangles.')

if __name__=='__main__':main()

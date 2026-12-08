"""Inspect the reloaded visible edge in world and camera coordinates."""
from pathlib import Path
import sys
import json
import numpy as np
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RailTurn891.model.build import KEY,BASE,STATIONS,BREAKS,OUT,prior,site,assembly,rail_faces
from K01HullJoints866 import clay

def boundary(tris):
    edges=Counter()
    for tri in tris:
        verts=[tuple(q) for q in tri.round(3)]
        for i in range(3):
            edges[tuple(sorted((verts[i],verts[(i+1)%3])))] += 1
    return {e:count for e,count in edges.items() if count!=2}

def sample(case,xs):
    mesh,_,_=prior.load(case,KEY)
    f=np.array(mesh.faces);idx=rail_faces(f);p=f[idx,:,:3];v=p.reshape(-1,3)
    crest=[]
    for x in xs:
        q=v[abs(v[:,0]-x)<.003];q=q[q[:,2]>q[:,2].max()-15]
        crest.append(q[np.argmax(q[:,1])])
    crest=np.array(crest)
    # Three-centimetre segments at the same stations in both exports.
    xx=np.arange(142.,194.,3.)
    zz=np.interp(xx,crest[:,0],crest[:,2])
    angles=np.degrees(np.arctan2(np.diff(zz),np.diff(xx)))
    positions=site.measure.Camera('boarding').project(crest)
    # The original jamb and sole are both outside the renewed band.
    low=p[(p[:,:,0].min(1)>=144.99)&(p[:,:,0].max(1)<=192.01)&(p[:,:,2].max(1)<28.)]
    low_keys=sorted(tuple(sorted(tuple(q) for q in tri.round(3))) for tri in low)
    return (dict(sampleX=xx.tolist(),segmentAnglesDeg=angles.round(3).tolist(),
                 peakChangeDeg=float(abs(np.diff(angles)).max()),screen=positions.round(2).tolist()),
            boundary(p),low_keys,crest)

def main():
    a,ea,sa,ca=sample(BASE,BREAKS);b,eb,sb,cb=sample(HERE.name,[141,*STATIONS,200])
    assert ea==eb and sa==sb and len(sa)>0
    for x in (141,145,192,200):
        assert np.allclose(ca[np.argmin(abs(ca[:,0]-x))],cb[np.argmin(abs(cb[:,0]-x))],atol=.002)
    assert b['peakChangeDeg']<a['peakChangeDeg']
    report=dict(before=a,after=b,matchingLowerTriangles=len(sa),changedBoundaryEdges=0)
    (OUT/'turn.json').write_text(json.dumps(report,indent=2))
    print('peak turn over equal steps',a['peakChangeDeg'],b['peakChangeDeg'],'visible endpoints',b['screen'][1:-1:4],flush=True)
    parts,piv=assembly()
    parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    dest=OUT/'review';dest.mkdir(exist_ok=True)
    clay.main((parts,piv),dest,solid=True,views=[('after-side',(1.59,-3.61,.51),(.10,-1.,.18),2.55),
        ('after-oblique',(1.58,-3.59,.50),(-.55,-1.,.28),2.55)])
if __name__=='__main__':main()

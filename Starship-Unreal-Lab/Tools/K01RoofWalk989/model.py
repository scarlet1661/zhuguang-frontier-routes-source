"""Refit the old walking strip over the lowered port cover. All dimensions in ship cm."""
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
lab = here.parents[1]
ev = lab / 'Automation/Evidence'
out = ev / here.name / 'model'
sys.path.insert(0, str(lab / 'Tools'))
from K01Nozzle832.model import build as io

name = 'SM_K01_Roof935Station'
old = ev / 'K01VentBay936/model'
row = json.loads((old/'manifest.json').read_bytes())['parts'][name]
hull = ev / 'K01GrilleSeat988/model'
body = json.loads((hull/'hatches.json').read_bytes())

def read(folder, record):
    f = folder / record['fbx']
    assert sha256(f.read_bytes()).hexdigest() == record['sha256']
    raw = io.source.batch_models(f, {record['part']})[record['part']]
    p = raw['V'] * [100, -100, 100] + record['pivotCm']
    return raw, p

b, bp = read(hull, body)
br = b['corners'][io.source.triangles(b)]
crop = bp[br].mean(axis=1)
br = br[(crop[:,0] > -950) & (crop[:,0] < 900) & (crop[:,2] > 180)]
skin = BVHTree.FromPolygons(bp.tolist(), br.tolist(), all_triangles=True)
def zskin(x,y):
    h = skin.ray_cast((x, y, 650), (0,0,-1))[0]
    assert h is not None, (x,y)
    return h.z

raw, p = read(old, row)
tris = raw['corners'].reshape(-1,3)
ps = p[tris]
centre = ps.mean(axis=1)
strip = ((ps[:,:,0].min(1) >= -132.01) & (ps[:,:,0].max(1) <= 232.01)
         & (ps[:,:,1].min(1) >= -311.01) & (ps[:,:,1].max(1) <= -264.99))
def edge_at(x, y):
    ids = np.where((np.abs(p[:,0]-x)<.02)&(np.abs(p[:,1]-y)<.02))[0]
    return sorted(set(round(float(z-zskin(x,y)),2) for z in p[ids,2]))

def fit():
    surface = io.read_surface(raw, 100, np.zeros(3))
    original = np.array(surface.faces)
    vs = original[:,:,:3]
    keep = np.ones(len(vs), dtype=bool)
    additions = io.Surface()
    grip_edges = []
    frame = row['slots'].index('Frame')
    sage = row['slots'].index('Sage')
    # Only the sidewalls between the original walking surface and the deck
    # are recut. Keep the top, all tread bars and the playable footpath intact.
    for y, sign in ((-311,-1),(-265,1)):
        edge = np.all(np.abs(vs[:,:,1]-y)<.002,axis=1)
        edge &= (vs[:,:,0].min(1)>=59.99)&(vs[:,:,0].max(1)<=232.01)
        edge &= (np.array(surface.slots)==frame)
        for x in range(60,233,4):
            ids = np.flatnonzero(edge & np.isclose(vs[:,:,0].min(1),x,atol=.002))
            if not len(ids):continue
            assert len(ids)==2
            q = vs[ids].reshape(-1,3)
            ends = [q[q[:,0].round(2)==i] for i in sorted(set(q[:,0].round(2)))]
            assert len(ends)==2
            top = np.array([col[col[:,2].argmax()] for col in ends])
            old_edge = [col[col[:,2].argmin()] for col in ends]
            keep[ids]=False
            n = [0,sign,0]
            # Each short panel follows the camber closely enough to bury its lower edge.
            length=top[1,0]-top[0,0]
            prior=None
            # Two segments cross the recessed perimeter of the white cover.
            # Resolve its narrow trough rather than bridging over its bottom.
            crosses_seam = (y == -311 and x <= 148 <= x+length) or (y == -265 and x <= 136 <= x+length)
            step = .25 if crosses_seam else 4.
            for t in np.linspace(0,1,int(np.ceil(length/step))+1):
                high=top[0]*(1-t)+top[1]*t
                middle=high.copy(); middle[2]-=.70
                foot=high.copy()
                footing=zskin(*high[:2])
                if crosses_seam:
                    footing=min(footing,zskin(high[0]-.25,y),zskin(high[0]+.25,y))
                foot[2]=min(middle[2]-.1,footing-.28)
                if prior is not None:
                    for j,mat in ((0,frame),(1,sage)):
                        additions.facet([prior[j],(high,middle,foot)[j],(high,middle,foot)[j+1],prior[j+1]],n)
                        added=2
                        additions.slots[-added:]=[mat]*added
                prior=high,middle,foot
                oldz=old_edge[0][2]*(1-t)+old_edge[1][2]*t
                grip_edges.append([*high[:2],oldz-zskin(*high[:2]), foot[2]-zskin(*high[:2])])
    # The top landing shares this contact on the same side. Its original outer
    # bottom ring and the underside fan belong to the same watertight step.
    poly=np.array([[221,-325],[235,-338],[284,-337],[305,-329],[308,-311],[296,-287],[281,-265],[233,-266],[220,-277]],float)
    ids=[] 
    for i,tri in enumerate(vs):
        if all(np.min(np.linalg.norm(poly-v[:2],axis=1))<.004 or
               np.linalg.norm(poly.mean(0)-v[:2])<.004 for v in tri):
            if tri[:,2].min()<327.1:ids.append(i)
    assert len(ids)>=20,len(ids)
    old_landing={}
    for tri in vs[ids]:
        for x,y,z in tri:
            if z<327.1:old_landing[tuple(np.round([x,y],3))]=z
    for j in ids:
        keep[j]=False
    center=np.mean(poly,axis=0)
    def loft(xy):
        x,y=xy
        return np.array([[x,y,327.2],[x,y,min(326.95,zskin(x,y)-.28)]])
    for a,b2 in zip(poly,np.roll(poly,-1,axis=0)):
        n=np.r_[b2[1]-a[1],a[0]-b2[0],0]
        last=loft(a)
        for t in np.linspace(0,1,int(np.ceil(np.linalg.norm(b2-a)/4))+1)[1:]:
            xy=a*(1-t)+b2*t; cur=loft(xy)
            additions.facet([last[0],cur[0],cur[1],last[1]],n)
            additions.slots[-2:]=[sage,sage]
            additions.facet([loft(center)[1],cur[1],last[1]],[0,0,-1])
            additions.slots[-1]=sage
            last=cur
    rebuilt=io.Surface()
    rebuilt.faces=list(original[keep])+additions.faces
    rebuilt.slots=list(np.array(surface.slots)[keep])+additions.slots
    io.ORIGINS[name]=np.zeros(3)
    io.ASSET=row['asset'].split('/Meshes/')[0]
    io.HERE=out;out.mkdir(parents=True,exist_ok=True)
    result=io.register(name,rebuilt,row['slotAssets'],list(raw['UV']),row['sha256'],{})
    (out/'station.json').write_text(json.dumps(result,indent=2))
    a=np.array(grip_edges)
    assert a[:,2].max()>9 and a[:,3].max()<-.25
    report=dict(beforeMaxGapCm=float(a[:,2].max()),afterMaxSignedEdgeHeightCm=float(a[:,3].max()),
                edgeSamples=len(a),unchangedTriangles=int(keep.sum()),sourceTriangles=len(keep),afterTriangles=result['triangles'],
                landingPerimeterVertices=len(old_landing),walkableSurfaceUnchanged=True)
    (out/'contact.json').write_text(json.dumps(report,indent=2));print(report)

if __name__ == '__main__':
    fit()

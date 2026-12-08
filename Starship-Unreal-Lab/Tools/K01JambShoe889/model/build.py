"""Form the K-01 boarding-side rail and its fixed jamb foot as one termination."""
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01BeamFoot888.model.build import actual_ring
from foot import KEY, prior
from K01BeamFoot888.model.foot import assembly, site

BASE = 'K01BeamFoot888'
OUT = TOOLS.parent / 'Automation/Evidence' / HERE.parent.name


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def lift_at(q):
    # Only the bottom return of the projecting ivory jamb is drawn upwards.
    # At the clear threshold and behind the outer skin the displacement is zero.
    x, y, z = q.T
    return smooth((x-119)/13)*smooth((y-352)/9)*np.maximum(16-z, 0)*.67


def form_jamb(faces):
    q = faces[:, :, :3].reshape(-1, 3).copy()
    n = faces[:, :, 3:6].reshape(-1, 3).copy()
    dz = lift_at(q)
    deriv = np.array([(lift_at(q+.001*d)-lift_at(q-.001*d))/.002 for d in np.eye(3)]).T
    n[:, 2] /= 1+deriv[:, 2]
    n[:, :2] -= n[:, 2:3]*deriv[:, :2]
    hit = dz > 0
    faces[:, :, 2] += dz.reshape(-1, 3)
    faces[:, :, 3:6] = np.where(hit[:, None], prior.unit(n), faces[:, :, 3:6].reshape(-1, 3)).reshape(-1,3,3)
    return int(hit.reshape(-1, 3).any(1).sum())


def find_group(p, groups, predicate):
    found = []
    for group in np.unique(groups):
        ids = np.flatnonzero(groups == group)
        q = p[ids]
        if predicate(q.min((0, 1)), q.max((0, 1))):
            found.append(ids)
    assert len(found) == 1
    return found[0]


def main():
    mesh, row, uv = prior.load(BASE, KEY)
    f = np.array(mesh.faces, dtype=float)
    s = np.asarray(mesh.slots)
    p = f[:, :, :3]
    groups = prior.islands(p)
    rail = find_group(p, groups, lambda lo,hi: abs(lo[0]-131)<.01 and hi[0]>900 and lo[1]>200 and hi[2]<90)
    post = find_group(p, groups, lambda lo,hi: abs(hi[0]-156)<.2 and lo[0]<-170 and lo[1]>330 and hi[2]>300)
    foot = f[post].copy()
    moved = form_jamb(foot)
    f[post] = foot
    end = actual_ring(f, rail, 217)
    replace = rail[p[rail, :, 0].max(1)<217.002]
    keep = np.ones(len(f), dtype=bool)
    keep[replace] = False
    surface = prior.io.Surface()
    surface.faces = list(f[keep])
    surface.slots = list(s[keep])

    # The landing has a level bearing and a flat lower return. The two straight
    # ramps start at different stations, as in the selected design reference.
    # (x, top z, bottom z, outer y, inner y); centimetres in ship space.
    stations = np.array([
        [125, 48.5,-10, 362.5,353.5], [132,48.5,-12,370.0,353.5],
        [141,48.5,-12,378.6,353.7], [145,48.5,-12,379.6,354.0],
        [155,48.5,-12,380.6,355.0], [162,49.0,-12,381.2,355.5],
        [168,53.5,-11.8,381.8,355.8], [192,73.7,12.8,382.5,358.6],
        [200,80.3,20.9,382.5,359.2], [204,81.8,23.0,382.5,359.4],
        [217,end[:,2].max(),end[:,2].min(),end[:,1].max(),end[:,1].min()]])
    ht=(end[:,2]-end[:,2].min())/np.ptp(end[:,2])
    dep=(end[:,1]-end[:,1].min())/np.ptp(end[:,1])
    rings = []
    for x, top, bot, outer, inner in stations:
        rings.append(np.column_stack((np.full(7,x),inner+dep*(outer-inner),bot+ht*(top-bot))))
    rings[-1] = end
    rings = np.array(rings)

    def emit(points, normal, mat):
        if np.dot(np.cross(points[1]-points[0],points[2]-points[0]),normal)<0:
            points = points[[0,2,1]]
        dims = np.delete(np.arange(3),np.abs(normal).argmax())
        tex = points[:,dims]/70
        surface.add(np.column_stack((points,np.tile(normal,(3,1)),tex,tex)),mat)
    for i in range(len(rings)-1):
        a,b = rings[i:i+2]
        for j,mat in enumerate([0,0,0,0,1,1,0]):
            k=(j+1)%7
            quad = np.array([a[j],b[j],b[k],a[k]])
            n = np.cross(quad[2]-quad[0],quad[3]-quad[1])
            n /= np.linalg.norm(n)
            if n@(quad.mean(0)-(a+b).mean(0)/2)<0:
                n=-n
            emit(quad[[0,1,2]],n,mat)
            emit(quad[[0,2,3]],n,mat)
    a = rings[0]
    for j in range(7):
        emit(np.array([a.mean(0),a[j],a[(j+1)%7]]),np.array([-1.,0.,0.]),0)
    prior.io.HERE=HERE
    prior.io.ASSET=row['asset'].split('/Meshes/')[0]
    prior.io.ORIGINS[KEY]=np.array(row['pivotCm'])
    spec=prior.io.register(KEY,surface,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={KEY:spec}),indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(sourceCase=BASE,sourceSha=row['sha256'],
        changedJambTriangles=moved,replacedRailTriangles=len(replace),stations=stations.tolist(),
        interface=end.tolist(),identicalSourceTriangles=int(keep.sum())-moved),indent=2))
    print('Jamb faces',moved,'rail faces',len(replace))

if __name__=='__main__':
    main()

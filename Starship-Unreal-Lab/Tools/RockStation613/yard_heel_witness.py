"""Bound distances on the actual 12 boom triangles by subdivision at selected azimuths."""
import heapq
from itertools import count
import json
import math
from pathlib import Path

import numpy as np

from yard_stack_detail import current, digest, lab, read, unpack


def check(tris, pivot, low, high, eps=.0005):
    queue = []
    serial = count()
    best = math.inf
    witness = None

    def admit(tri):
        nonlocal best,witness
        lo,hi = tri.min(0),tri.max(0)
        far = np.maximum(abs(lo[:2]-pivot),abs(hi[:2]-pivot))
        near = np.maximum(np.maximum(lo[:2]-pivot,pivot-hi[:2]),0.)
        if far@far<9 or near@near>64:
            return
        lower = float(np.linalg.norm(np.maximum(np.maximum(low-hi,lo-high),0.)))
        if lower>=best:
            return
        for p in tri:
            r = p[:2]-pivot
            if 9<=r@r<=64:
                d = float(np.linalg.norm(p-np.clip(p,low,high)))
                if d<best:
                    best,witness = d,p
        if lower<best:
            heapq.heappush(queue,(lower,next(serial),tri))

    for tri in tris:
        admit(tri)
    while queue and best-queue[0][0]>eps:
        _,_,triangle = heapq.heappop(queue)
        edges = triangle-np.roll(triangle,-1,axis=0)
        i = int(np.argmax((edges*edges).sum(1)))
        a,b,c = np.roll(triangle,-i,axis=0)
        midpoint = (a+b)/2
        admit(np.array([a,midpoint,c]))
        admit(np.array([midpoint,b,c]))
    return dict(lowerM=min(queue[0][0],best) if queue else best,upperM=best,boomPoint=witness.tolist(),
                closestBeam=np.clip(witness,low,high).tolist())


def main():
    p = lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/erratum-yard-crane-reach-p0'
    h = read(p/'data/heel.json')
    scope = read(current/'scope.json')
    mesh = scope['lods']['2']
    fbx = Path(mesh['file'])
    assert digest(fbx)==mesh['sha256']
    tris = unpack(fbx)['tris'][mesh['faces']][:,:,[1,0,2]]/100 + np.array(scope['row']['locationUeCm'])/100
    pivot = np.array([-32.,-71.])
    rest = math.degrees(math.atan2(-40,42))
    low,high = np.array([[-32.5,-131.6,36.25],[-31.5,-70.4,37.45]])
    rows = {}
    witnesses = [h['E1side']['witness_minus98'],h['W1moveHeel']['endPick'],h['W1moveHeel']['endPlace']]
    for angle in (-150,-115.7,-99.364,-98.215,-98.,-77.52):
        a = math.radians(angle-rest)
        c,s = math.cos(a),math.sin(a)
        placed = tris.copy()
        placed[:,:,:2] = (tris[:,:,:2]-pivot) @ [[c,s],[-s,c]] + pivot
        row = check(placed,pivot,low,high)
        for w in witnesses:
            if w['deg']==angle:
                # A point box gives the actual distance to the submitted witness.
                point=np.array(w['boomPoint'])
                row['submittedDistance']=w['dM']
                row['distanceFromSubmittedPointToHeelM']=check(placed,pivot,point,point,eps=.0002)['lowerM']
        rows[str(angle)]=row
        print(angle,round(row['lowerM'],6),round(row['upperM'],6),row.get('distanceFromSubmittedPointToHeelM'),flush=True)
    (current/'erratum-witnesses.json').write_text(json.dumps(dict(manifestSHA=digest(p/'SHA256SUMS.txt'),sourceFBX=digest(fbx),
        method='Longest-edge subdivision of the 12 installed boom triangles. AABB-to-solid distance lower bound, valid triangle vertices give the upper bound. Only annulus 3..8 m, fixed azimuth checks, not a slew certificate.',
        checks=rows),indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()

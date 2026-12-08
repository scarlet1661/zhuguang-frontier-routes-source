"""Check station-space service paths separately from the neighbour bay's hull fit."""
from itertools import product
from pathlib import Path

import numpy as np

from hangar646 import L, out, pkg, read, ref, write
from hub_views645 import projected_bounds


def boarding():
    manifest = read(L/'SourceData/import-manifest.json')
    bindings = read(L/'SourceData/runtime-bindings.json')
    oracle = read(L/'SourceData/runtime-unity-oracle.json')
    nodes = {n['id']: n for n in bindings['nodes']}
    parents = {a['actor']: a['node'] for a in bindings['actors']}
    groups = {}
    for row in manifest['parts'] + manifest['colliders']:
        if 'ShipBoarding/' not in row['sourcePath']:
            continue
        node = nodes[parents[row['id']]]
        # Source mesh AABBs are in world UE cm; node matrices are in Unity metres.
        corners = np.array(list(product(*zip(row['boundsMin'], row['boundsMax']))))[:,[1,2,0]]/100
        local = np.linalg.solve(np.reshape(node['world'], (4,4)), np.c_[corners, np.ones(8)].T)
        groups.setdefault(node['source'], []).append(local)
    groups = {key: np.concatenate(points, axis=1) for key, points in groups.items()}
    poses = {n['source']:np.reshape(n['world'], (4,4)) for n in nodes.values()}
    samples = []
    for frame in oracle['frames']:
        current = {p['id']:np.reshape(p['world'],(4,4)) for p in frame['poses']}
        # Bindings can contain static children of animated parents omitted by the oracle.
        transforms = {}
        for node in bindings['nodes']:
            key = node['source']
            if key in current:
                transforms[key] = current[key]
            elif node['parent']:
                parent = nodes[node['parent']]['source']
                transforms[key] = transforms[parent] @ np.linalg.solve(poses[parent], poses[key])
            else:
                transforms[key] = poses[key]
        points = np.concatenate([(transforms[k] @ v)[[2,0,1]] for k,v in groups.items()], axis=1)
        samples.append([points.min(axis=1),points.max(axis=1)])
    array = np.array(samples)
    return dict(source='runtime-unity-oracle.json x deployed ShipBoarding mesh and contact AABB corners; conservative boxes; 101 samples',
                fullOpenShipLocalM=array[-1].round(3).tolist(),sampledShipLocalM=[array[:,0].min(0).round(3).tolist(),array[:,1].max(0).round(3).tolist()])


def main():
    fit = read(pkg/'data/ship-fit.json')
    wall = read(pkg/'data/layout.json')['dimensions']['inner']
    vessel = L/'Content/Vessels/C03/bindings.json'
    paths = read(vessel)['routes']['routes']
    c03 = []
    for route in paths:
        for k in route['keys']:
            pos = np.array(k['roverCm'][:2])/100 + fit['parkedOrigins']['C03']
            c03.append(dict(slot=route['slot'],time=k['time'],siteM=pos.tolist()))
    outside = [p for p in c03 if p['siteM'][1]<wall[2]]
    views = read(out.parent/'Hub645/views-for-claude.json')['photos']
    native = read(out/'asset.json')['boundsCm']
    # World04 import-axis correction at the station root (+90 degrees around up).
    box = [[-14900-native[1][1],6000+native[0][0],-205+native[0][2]],
           [-14900-native[0][1],6000+native[1][0],-205+native[1][2]]]
    board = boarding()
    y = fit['parkedOrigins']['K01'][1]
    parked = y+28
    dock = fit['offStationDock']['airlockTube']
    # Straight lateral translation, fixed heading, then a straight entry.
    # The union of endpoint AABBs is an exact swept box for each axial leg.
    assembly=read(Path(read(out.parent/'BerthContact641/normal/packaged-world/review.json')['actual']['path']))
    sources={p['id']:np.array(p['boundsUeCm'])/100 for p in assembly['pieces'] if p['id'].startswith('outer_hub/')}
    lane={}
    for ship in ('K01','C03'):
        origin=fit['parkedOrigins'][ship]
        if ship=='K01':
            footprint=fit['k01HullBoundsM']
            limits=np.array([footprint['min'],footprint['max']])
        else:
            limits=np.array([[-16.85,-5.93,-2.60],[12,5.93,4.48]])
        z=-2.05-limits[0,2]+.5
        path=np.array([[-190,0,z],[-190,60,z],[*origin,z]])
        hits=set()
        for a,b in zip(path,path[1:]):
            low=np.minimum(a,b)+limits[0]
            high=np.maximum(a,b)+limits[1]
            hits.update(k for k,(lo,hi) in sources.items() if (low<hi).all() and (high>lo).all())
        lane[ship]=dict(localWaypointsM=path.tolist(),headingDeg=0,installedObstacleAABBOverlaps=sorted(hits),
                        maxShipXDuringNorthExitM=round(-190+limits[1,0],3),floorClearM=.5)
    result = dict(testOnly=True,wallInteriorM=wall,nativeSiteBoundsCm=box,
        projectionOnInstalledViews={p['file']:projected_bounds(p,box,p['size']) for p in views},
        k01=dict(boarding=board,boardingNorthWallMarginAtFullExtensionM=round(wall[3]-y-board['fullOpenShipLocalM'][1][1],3),
                 roverParkSiteY=parked,roverBeyondNorthWallM=parked-wall[3],
                 inboundCrossesNorthWall=True,source='WayfarerCargo.cpp At/Base/ParkPosition and WayfarerMechanisms.h Unity'),
        c03=dict(loadedRouteSource=ref(vessel),southWallY=wall[2],outsideSouthWall=outside,
                 maxCentreOvershootM=round(wall[2]-min(p['siteM'][1] for p in outside),3)),
        westBranchStudy=dict(ships=lane,objects=len(sources),status='Design only; translate north while aligned +X, then enter straight; reverse to depart. No guidance or flight dynamics test.'),
        largeDock=dict(planarTubeLengthM=float(np.linalg.norm(np.subtract(dock['to'],dock['from']))),
                       finalHeadingForPortSideWest='-Y',hallConnection='absent'))
    write(out/'operations.json',result)
    originals={}
    for height in (720,1080):
        folder=out/str(height)
        assert read(folder/'status.json')['passed']
        hashes=read(folder/'originals.json')
        frames=read(folder/'phase-108.json')['presentationMetrics']['samples']
        originals[str(height)]=[]
        for frame in frames:
            photo=ref(folder/frame['file'])
            assert photo['sha256']==hashes[frame['file']]
            originals[str(height)].append(dict(**photo,**frame))
    write(out/'originals-for-claude.json',dict(testOnly=True,installed=False,photos=originals,ordinaryFlightViews=ref(out.parent/'Hub645/views-for-claude.json'),operations=ref(out/'operations.json')))
    print('K01',result['k01']);print('C03',len(outside),result['c03']['maxCentreOvershootM'])
    print('views',result['projectionOnInstalledViews'])


if __name__=='__main__':
    main()

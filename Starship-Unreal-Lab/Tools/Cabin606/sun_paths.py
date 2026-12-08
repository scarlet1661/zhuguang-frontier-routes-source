"""Trace three existing wall samples towards the catalogue star through original ship FBXs."""
from functools import lru_cache
import numpy as np

from probe import E, L, SOURCE, module, read, ref, write


def hits(origin, direction, triangles):
    e = triangles[:, 1:] - triangles[:, :1]
    cross = np.cross(direction, e[:, 1])
    det = (e[:, 0] * cross).sum(axis=1)
    inv = np.divide(1., det, out=np.zeros_like(det), where=abs(det) > 1e-9)
    delta = origin - triangles[:, 0]
    u = (delta * cross).sum(axis=1) * inv
    q = np.cross(delta, e[:, 0])
    v = (q @ direction) * inv
    d = (q * e[:, 1]).sum(axis=1) * inv
    mask = (abs(det)>1e-9) & (u>=0) & (v>=0) & (u+v<=1) & (d>.02) & (d<5000)
    return [(int(face),float(d[face])) for face in np.flatnonzero(mask)]


def main():
    frames = read(E/'720/phase-108.json')['presentationMetrics']['samples']
    flight = frames[0]['state']['flight']
    assert flight['dock'] == flight['scene_context'] == 'outer_hub' and flight['pos']==[-9000,2000,5000]
    assert flight['yaw'] == flight['pitch'] == 0
    private = L / SOURCE / 'Private'
    catalog, star, locations = [private/name for name in ('WayfarerCatalog.cpp','WayfarerWorldReference.cpp','WayfarerStellar.cpp')]
    assert 'FVector3f(-9000,2000,5000)' in catalog.read_text('utf8')
    assert 'FVector3d(74795114062.30127,26749107915.682785,-24995245873.918896)' in star.read_text('utf8')
    assert 'FVector3d(80e9,4e9,32e9),FVector3d(0,1,0)' in locations.read_text('utf8')
    delta=np.array([74795114062.30127,26749107915.682785,-24995245873.918896])-np.array([80e9,4e9,32e9])
    # At outer_hub the catalogue frame has back=+Z, right=+X, up=+Y.
    direction=np.array([-delta[2],delta[0],delta[1]])/np.linalg.norm(delta)
    survey=read(L/'Automation/Evidence/Cabin604/source-survey.json')
    positions={}
    for p in read(E/'wall-samples.json')['points']:
        row=next(s['nearest'][0] for s in survey['pixels'] if s['pixel']==p)
        positions[tuple(p)]=np.array(row['pointCm'])
    manifest=read(L/'SourceData/import-manifest.json')
    materials={m['id']:m for m in manifest['materials']}
    parser=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1/source/fbx_raw.py'
    raw=module('ray606',parser)
    raw.parse_fbx=lru_cache(maxsize=24)(raw.parse_fbx)
    rows={pixel:[] for pixel in positions}
    for part in manifest['parts']:
        if part['kind']!='visual' or not part.get('fbx'):
            continue
        rays=[]
        for pixel, pos in positions.items():
            extent=np.array([part['boundsMin'],part['boundsMax']])
            a,b=np.sort((extent-pos)/direction,axis=0)
            if max(.02,a.max())<=min(5000.,b.min()):
                rays.append(pixel)
        if not rays:
            continue
        src=L/'SourceData/FBX'/part['fbx']
        m=raw.model_mesh(src,part['id'])
        verts=np.array(m['vertices'])*[100,-100,100]+part['origin']
        tris=verts[np.array(m['polygons'],int)]
        for pixel in rays:
            for face,d in hits(positions[pixel],direction,tris):
                rows[pixel].append(dict(part=part['id'],name=part['name'],face=face,distanceCm=round(d,3),
                    opaqueSlotsOnly=all(not materials[s]['transparent'] for s in part['slots']),sourceShadow=part.get('shadow')))
    report=[dict(pixel=list(p),surfaceCm=positions[p].tolist(),intersections=sorted(rs,key=lambda h:h['distanceCm'])) for p,rs in rows.items()]
    write(E/'sun-source-paths.json',dict(task='MAIN606',model='catalogue sun and original ship meshes',toSunShip=direction.tolist(),rays=report,
        scope='Double-sided raw visible-model triangles out to 50 m. The runtime and station geometry, replacement meshes, directional light component and raster culling are outside this test.',
        inputs=[ref(p) for p in (catalog,star,locations,private/'WayfarerWorldLayers.cpp',parser,L/'SourceData/import-manifest.json',E/'wall-samples.json')]))
    for row in report:
        print(row['pixel'],[(c['part'],c['name'],c['distanceCm'],c['sourceShadow']) for c in row['intersections']])


if __name__=='__main__':
    main()

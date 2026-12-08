"""Map the K01 windshield's geometric reflection to source geometry in the Haven hangar."""
from collections import Counter
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw

from canopy636 import L, read, write, sha, ref, read_panes, parser, xyz, ue_basis
from compare636 import front_mask


def intersect(origins, directions, triangles):
    """Nearest two-sided triangle along each unit ray, in centimetres."""
    nearest = np.full(len(origins), np.inf)
    face = np.full(len(origins), -1)
    for i, (a, b, c) in enumerate(triangles):
        u, v = b-a, c-a
        cross = np.cross(u, v)
        denom = directions @ cross
        if np.linalg.norm(cross) < 1e-8:
            continue
        distance = np.divide((a-origins) @ cross, denom,
                             out=np.full_like(denom, np.inf), where=np.abs(denom)>1e-10)
        idx = np.flatnonzero((distance>.01) & (distance<nearest))
        if len(idx):
            delta = origins[idx]-a+directions[idx]*distance[idx,None]
            weights = delta @ np.linalg.pinv(np.stack([u,v]))
            keep = idx[(weights.min(1)>=-1e-8) & (weights.sum(1)<=1+1e-8)]
            nearest[keep], face[keep] = distance[keep], i
    return nearest, face


@lru_cache(maxsize=192)
def geometry(path, pid):
    return parser.model_mesh(path,pid)


def measure(offset, pane, source, world, frame, cam, out, active):
    """Offsets rotate the recorded orbit, at constant target, radius, elevation and FOV."""
    target=np.array([-87.6,42.014,123.393])
    cam=dict(cam)
    if offset:
        angle=np.deg2rad(offset)
        c,s=np.cos(angle),np.sin(angle)
        position=target+np.array([[c,-s,0],[s,c,0],[0,0,1]])@(xyz(cam['eye'])-target)
        rot=xyz(cam['rotation'])+[0,offset,0]
        cam.update(eye='X=%f Y=%f Z=%f'%tuple(position),rotation='P=%f Y=%f R=%f'%tuple(rot))
    return trace(pane, source, world, frame, cam, out, active, offset)


def main():
    evidence = L/'Automation/Evidence'
    prior = evidence/'Canopy636'
    out = evidence/'Canopy642'
    source = L/'SourceData/RuntimeWorld'
    world = read(source/'import-manifest.json')
    frame = prior/'720/external-before.png'
    assert sha(frame)==read(prior/'comparison.json')['samples'][frame.name]['frames'][0]['sha256']
    cam, = [s for s in read(prior/'720/phase-108.json')['presentationMetrics']['samples'] if s['file']==frame.name]
    pane = next(p for p in read_panes() if p[0]=='part_01822')
    active = {a['actor'] for a in read(source/'bindings.json')['actors']}
    out.mkdir(exist_ok=True)
    offsets=[0,-5,5,-10,10,-15,15]
    views=[measure(k,pane,source,world,frame,cam,out,active) for k in offsets]
    write(out/'hangar-paths.json',dict(frame=ref(frame),pane=pane[-1]['fbx'],world=ref(source/'import-manifest.json'),
          bindings=ref(source/'bindings.json'),views=views,
          scope='Geometric reflection at projected front-pane pixel centres. Only zero yaw offset uses a photographed camera. Only the Haven freight hangar source meshes in rest pose are intersected. Foreground occlusion, ship reflections, other station pieces, shading normals, roughness, light and exposure are not simulated. Colours are object IDs, not rendered reflections.'))


def trace(pane,source,world,frame,cam,out,active,offset):
    tris = pane[1]
    eye = xyz(cam['eye'])
    axes = ue_basis(xyz(cam['rotation']))
    photo = Image.open(frame).convert('RGB')
    w,h = photo.size
    x0,y0,x1,y1 = front_mask(photo.size,cam,tris).getbbox()
    ys,xs = np.mgrid[y0:y1,x0:x1]
    focal = w*.5/np.tan(np.deg2rad(cam['fov']/2))
    view = axes[0]+((xs.ravel()[:,None]+.5-w/2)*axes[1]-(ys.ravel()[:,None]+.5-h/2)*axes[2])/focal
    view /= np.linalg.norm(view,axis=1,keepdims=True)
    d, f = intersect(np.broadcast_to(eye,view.shape),view,tris)
    mask = f>=0
    ray = view[mask]
    rays_at = eye+ray*d[mask,None]
    normals = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    normals /= np.linalg.norm(normals,axis=1,keepdims=True)
    n = normals[f[mask]]
    mirror = ray-2*(ray*n).sum(1,keepdims=True)*n
    assert np.allclose(np.linalg.norm(mirror,axis=1),1)
    depths = np.full(len(ray),np.inf)
    owners = np.full(len(ray),'',dtype=object)
    batches = {}
    for part in world['parts']:
        if part['id'] not in active or not part['sourceId'].startswith('world/haven/FreightHangar/') or part['kind']!='visual':
            continue
        bounds = np.array([part['boundsMin'],part['boundsMax']])
        with np.errstate(divide='ignore'):
            lo, hi = np.sort((bounds[:,None,:]-rays_at[None,:,:])/mirror,axis=0)
        idx = np.flatnonzero(np.maximum(lo.max(1),.01)<=np.minimum(hi.min(1),depths)+.001)
        if not len(idx):
            continue
        path = source/'FBX'/part['fbx']
        geo = geometry(path,part['id'])
        verts = np.array(geo['vertices'])*[100,-100,100]+part['origin']
        assert np.allclose([verts.min(0),verts.max(0)],bounds,atol=.03,rtol=0), part['id']
        if path not in batches:
            batches[path]=ref(path)
        dist,_=intersect(rays_at[idx],mirror[idx],verts[np.asarray(geo['polygons'])])
        better = dist<depths[idx]
        depths[idx[better]],owners[idx[better]]=dist[better],part['id']
    by_id={p['id']:p for p in world['parts']}
    groups=Counter(owners)
    rows=[dict(id=k,name=by_id[k]['sourcePath'] if k else 'no hangar intersection',
               pixels=int(v),slots=by_id[k]['slots'] if k else []) for k,v in groups.most_common()]
    for row in rows:
        if not row['id']:
            continue
        part=by_id[row['id']]
        g=geometry(source/'FBX'/part['fbx'],part['id'])
        points=np.array(g['vertices'])*[100,-100,100]+part['origin']
        faces=points[np.asarray(g['polygons'])]
        dist,_=intersect(rays_at,ray,faces)
        row['sameSurfaceOnStraightThroughRay']=int(np.sum((owners==row['id']) & np.isfinite(dist)))
    colors=[(48,169,195),(246,180,69),(156,111,205),(132,195,107),(196,105,108),(142,148,159)]
    display=np.array(photo)
    px,py=xs.ravel()[mask],ys.ravel()[mask]
    for i,row in enumerate(rows):
        ids=owners==row['id']
        display[py[ids],px[ids]]=colors[i%len(colors)]
    if offset==0:
        board=Image.fromarray(display)
        draw=ImageDraw.Draw(board)
        for i,row in enumerate(rows[:6]):
            y=76+i*23
            draw.rectangle([22,y,36,y+13],fill=colors[i])
            draw.text((43,y),f"{row['id'] or 'no hit'}   {row['pixels']} px",fill='white',stroke_width=1,stroke_fill='black')
        board.save(out/'external-hangar-hit-map.png')
    elif rows:
        ids=np.full(display.shape,26,dtype=np.uint8)
        ids[py,px]=display[py,px]
        Image.fromarray(ids[y0:y1,x0:x1]).save(out/f'predicted-{offset:+d}.png')
        if offset==-5:
            wall_masks=np.zeros((h,w),dtype=np.uint8)
            wall_masks[py,px]=np.select([owners=='wpart_00329',owners=='wpart_00281'],[1,2],default=0)
            Image.fromarray(wall_masks).save(out/'wall-regions.png')
    print(offset,len(ray),[(r['id'],r['pixels']) for r in rows[:5]])
    return dict(yawOffset=offset,eye=cam['eye'],rotation=cam['rotation'],fov=cam['fov'],pixels=len(ray),
                queriedBatches=list(batches.values()),nearestHangarSurfaces=rows)


if __name__=='__main__':
    main()

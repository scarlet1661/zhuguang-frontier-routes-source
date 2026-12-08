"""Which exterior ship surfaces can reflect in the K01 windshield at the mine approach?"""
from collections import Counter

import numpy as np
from PIL import Image

from berth_panels653 import L, surfaces, ref, read, write, ue_basis, xyz
from hangar_reflection_paths import intersect, read_panes
from hatch_review655 import project, zbuffer


def hull_hits(points, rays, hull, ids):
    nearest = np.full(len(points), np.inf)
    owners = np.full(len(points), '', dtype=object)
    # Group broad phase also handles planar groups and rays parallel to an axis.
    still = np.abs(rays) < 1e-12
    direction = np.where(still, 1., rays)
    for pid in np.unique(ids):
        tris = hull[ids == pid]
        lo, hi = tris.min((0,1)), tris.max((0,1))
        a, b = (lo-points)/direction, (hi-points)/direction
        enter = np.where(still,-np.inf,np.minimum(a,b)).max(1)
        leave = np.where(still,np.inf,np.maximum(a,b)).min(1)
        outside = np.any(still & ((points<lo)|(points>hi)), axis=1)
        pick = np.flatnonzero(~outside & (leave>=np.maximum(enter,.01)) & (enter<nearest))
        if len(pick):
            d, _ = intersect(points[pick],rays[pick],tris)
            improved = d < nearest[pick]
            nearest[pick[improved]] = d[improved]
            owners[pick[improved]] = pid
    return nearest, owners


def visible_reflections(root, name, panes, hull):
    record = read(root/'captures.json')
    frame = root/name
    assert record['images'][name]==ref(frame)['sha256']
    shot = next(s for s in record['samples'] if s['file']==name)
    camera = dict(eye=shot['camera'], rot=shot['rotation'], fov=shot['fov'])
    eye = xyz(camera['eye'])
    front,right,up = ue_basis(xyz(camera['rot']))
    photo = np.asarray(Image.open(frame).convert('RGB'))
    h,w = photo.shape[:2]
    f = w*.5/np.tan(np.deg2rad(camera['fov']*.5))
    mesh = np.concatenate([p[1] for p in panes])
    names = np.concatenate([np.repeat(p[0],len(p[1])) for p in panes])
    proj = project(mesh,camera,w,h)
    x0,y0 = np.floor(proj[:,:,:2].min((0,1))).astype(int)
    x1,y1 = np.ceil(proj[:,:,:2].max((0,1))).astype(int)
    box = (x0,y0,x1,y1)
    y,x = np.mgrid[y0:y1,x0:x1]
    view = front + ((x.ravel()+.5-w/2)[:,None]*right-(y.ravel()+.5-h/2)[:,None]*up)/f
    view /= np.linalg.norm(view,axis=1)[:,None]
    depth,face = intersect(np.broadcast_to(eye,view.shape),view,mesh)
    opaque = zbuffer(project(hull,camera,w,h),box).ravel()
    visible = (face>=0) & (1/(depth*(view@front)) >= opaque)
    y,x = y.ravel()[visible],x.ravel()[visible]
    points = eye + view[visible]*depth[visible,None]
    a,b,c = mesh[face[visible]].transpose(1,0,2)
    normal = np.cross(b-a,c-a)
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    cosine = (normal*view[visible]).sum(1)
    mirror = view[visible]-2*cosine[:,None]*normal
    return shot, photo, box, y, x, points, mirror, names[face[visible]]


def measure(height, folder, panes, hull, ids):
    root = folder.parent/'normal/shipping'/str(height)
    name = 'approach-near.png'
    shot,photo,box,y,x,points,mirror,visible_panes = visible_reflections(root,name,panes,hull)
    frame = root/name
    camera = dict(eye=shot['camera'], rot=shot['rotation'], fov=shot['fov'])
    x0,y0,x1,y1 = box
    distance,owner = hull_hits(points,mirror,hull,ids)
    hit = np.isfinite(distance)
    evidence = photo.copy()
    evidence[y,x] = [56,143,162]
    evidence[y[hit],x[hit]] = [247,177,67]
    board = Image.new('RGB',(2*(x1-x0+20)+2,y1-y0+18))
    clip = (x0-10,y0-9,x1+10,y1+9)
    for i,array in enumerate((photo,evidence)):
        board.paste(Image.fromarray(array).crop(clip),(i*(x1-x0+22),0))
    board.save(folder/f'glass-paths-{height}.png')
    rows={}
    for pid in (p[0] for p in panes):
        visible_here = visible_panes==pid
        matches = visible_here & hit
        rows[pid]=dict(visible=int(visible_here.sum()),reflectShip=int(matches.sum()),
                       firstHitParts=dict(Counter(owner[matches]).most_common()),
                       distanceRangeCm=[float(distance[matches].min()),float(distance[matches].max())] if matches.any() else [])
    return dict(frame=ref(frame),camera=camera,panes=rows)


def ship_geometry():
    hull,ids,slots,sources = surfaces()
    panes=read_panes()
    frame_path=L/'Automation/Evidence/Review381/native/reload.json'
    frame=read(frame_path)
    assert frame['passed'] and frame['triangles']==142 and frame['slots']==['mat_0202']
    pillar=np.array(frame['positions'])[np.array(frame['indices']).reshape(-1,3)]
    old=hull[ids=='part_01838']
    for bound in (np.min,np.max):
        assert np.allclose(bound(old,axis=(0,1)),bound(pillar,axis=(0,1)),atol=.01,rtol=0)
    keep=~np.isin(ids,[p[0] for p in panes]+['part_01838']) & ~np.isin(slots,['mat_0192','mat_0193'])
    hull=np.concatenate([hull[keep],pillar])
    ids=np.concatenate([ids[keep],np.repeat('part_01838',len(pillar))])
    sources.append(ref(frame_path))
    return panes,hull,ids,sources


def main():
    folder = L/'Automation/Evidence/Notch713/glass-self'
    folder.mkdir(exist_ok=True)
    panes,hull,ids,sources = ship_geometry()
    views={h:measure(h,folder,panes,hull,ids) for h in (720,1080)}
    write(folder/'paths.json',dict(views=views,sources=sources,
          scope='Source geometric mirror rays after nearest opaque source-shell visibility; six exterior replacements and reopened C-prime pillar. '
                'Excludes cabin interiors, moving equipment, scene environment, roughness, refraction and shader response. '
                'Teal = visible sampled pane, amber = geometric self-reflection. This is a source ID overlay, not an engine render.'))
    for h,v in views.items():print(h,v['panes'])


if __name__=='__main__':
    main()

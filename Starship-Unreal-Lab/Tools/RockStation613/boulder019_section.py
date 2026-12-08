"""Clip a single visible corner of the existing 019 boulder in a CPU camera study."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from transfer659_sight import evidence, lab, mine_rows, read, site
from site_checks import hits
sys.path.insert(0, str(lab / 'Tools/Foundation574'))
from check_views import sha, ue_basis, write, xyz


def intersections(triangles, eye, rays):
    # One distance per triangle and pixel centre. Rays are not normalized.
    distances = np.full((len(triangles), len(rays)), np.inf)
    for i, (a, b, c) in enumerate(triangles):
        ab, ac = b-a, c-a
        p = np.cross(rays, ac)
        det = p @ ab
        valid = abs(det) > 1e-9
        denominator = np.where(valid, det, 1.)
        offset = eye-a
        q = np.cross(offset, ab)
        u, v = (p @ offset)/denominator, (rays @ q)/denominator
        distance = (ac @ q)/denominator
        hit = valid & (u >= 0.) & (v >= 0.) & (u+v <= 1.) & (distance > 0.)
        distances[i, hit] = distance[hit]
    return distances


def study(height, frame, scene, plane_normal, plane_offset, out):
    folder = evidence / 'Foreground665/terminal/shipping' / str(height)
    cam = next(row for row in read(folder/'phase-108.json')['presentationMetrics']['samples']
               if row['file'] == frame)
    source = folder/frame
    assert sha(source) == read(folder/'originals.json')[frame]
    photo = Image.open(source).convert('RGB')
    width = photo.width
    assert photo.size == (height*16//9, height)
    eye = xyz(cam['siteCameraCm'])/100
    axes = ue_basis(xyz(cam['rotation'])) @ ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    focal = width/2 / np.tan(np.deg2rad(cam['fov']/2))
    stone = scene['019']
    camera_vertices = (stone.reshape(-1,3)-eye) @ axes.T
    assert camera_vertices[:,0].min() > 0
    uv = [width/2,height/2]+camera_vertices[:,1:]/camera_vertices[:,:1]*[focal,-focal]
    bounds = np.r_[np.floor(uv.min(0)),np.ceil(uv.max(0))].astype(int)
    x0,y0,x1,y1 = bounds
    result = dict(file=str(source), sha256=sha(source), screenBounds=bounds.tolist())
    if x1<=0 or x0>=width or y1<=0 or y0>=height:
        return dict(result, offscreen=True)
    x0,y0,x1,y1 = max(0,x0),max(0,y0),min(width,x1),min(height,y1)
    y,x = np.mgrid[y0:y1,x0:x1]
    rays = axes[0]+((x.ravel()+.5-width/2)[:,None]*axes[1]-(y.ravel()+.5-height/2)[:,None]*axes[2])/focal
    faces = np.concatenate([t for name,t in scene.items() if name!='019'])
    # Retain all faces intersecting the four side planes and the camera near plane.
    # This also handles triangles straddling the eye without perspective division.
    z,r,u = ((faces-eye)@axes.T).transpose(2,0,1)
    relevant = (z>0).any(1)
    for test in (focal*r-(x0-width/2)*z,(x1-width/2)*z-focal*r,
                 (height/2-y0)*z-focal*u,focal*u-(height/2-y1)*z):
        relevant &= (test>=0).any(1)
    other = intersections(faces[relevant],eye,rays).min(0)
    dist = intersections(stone,eye,rays)
    first,owners = dist.min(0),dist.argmin(0)
    seen = first < other
    cap = (plane_offset-eye@plane_normal)/(rays@plane_normal)
    inside = np.sum(dist<cap,axis=0)%2 == 1
    # Camera lies on the discarded side and every tested ray enters the halfspace.
    assert eye@plane_normal > plane_offset and np.all(rays@plane_normal < 0)
    cutoff = first < cap
    new_first = np.where(inside,cap,np.where(dist>=cap,dist,np.inf).min(0))
    new_seen = new_first < other
    exposed = inside & new_seen & seen & cutoff
    removed = seen & ~new_seen
    assert not np.any(new_seen & ~seen)
    result.update(visibleStonePixels=int(seen.sum()), exposedPlanePixels=int(exposed.sum()),
                  lostStonePixels=int(removed.sum()))
    if height==720 and frame=='approach-near.png':
        # Diagnostic overlay, yellow for revealed cut, cyan for lost stone footprint.
        marked = np.array(photo)
        region = marked[y0:y1,x0:x1]
        region[exposed.reshape(y.shape)] = (234,155,49)
        region[removed.reshape(y.shape)] = (59,199,217)
        Image.fromarray(marked).save(out/'approach-section-overlay.png')
        # Both panels use the same flat geometric normals and directional light.
        # Unknown colour behind the removed wedge is deliberately left neutral.
        normals = np.cross(stone[:,1]-stone[:,0],stone[:,2]-stone[:,0])
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        normals *= np.where(((stone.mean(1)-stone.mean((0,1)))*normals).sum(1)<0,-1.,1.)[:,None]
        light = np.array([.878,-.252,.407])
        def grey(direction):
            return np.uint8(np.rint(45+150*np.clip(direction@light,0,1)))
        before = np.full(seen.shape,26,dtype=np.uint8)
        before[seen] = grey(normals[owners[seen]])
        after = before.copy()
        after[removed] = 26
        after[exposed] = grey(plane_normal)
        for name,panel in [('before',before),('after',after)]:
            Image.fromarray(panel.reshape(y.shape)).save(out/f'single-grey-{name}.png')
    return result


def main():
    out = evidence/'Boulder019'
    out.mkdir(exist_ok=True)
    scene, low, high = site()
    archived = mine_rows('Foreground665')
    assert archived == mine_rows('ServiceLamp691') and 'belt_mine/015' not in archived
    stone = scene['019']
    assert np.allclose(np.array([stone.min((0,1)),stone.max((0,1))])*100,
                       archived['belt_mine/019']['boundsUeCm'],atol=.01)
    # Include the later south bridge by its enclosing box as a conservative occluder.
    corners = np.array([[x,y,z] for z in (low[2],high[2]) for y in (low[1],high[1]) for x in (low[0],high[0])])
    quads = [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]
    scene['bridge-envelope'] = corners[[t for a,b,c,d in quads for t in ((a,b,c),(a,c,d))]]
    n = np.array([.64,-.26,.72])
    n /= np.linalg.norm(n)
    depth = 2.0
    threshold = float(np.max(stone@n)-depth)
    # The overhead cavern roof is also rock00. Select the actual nearby floor
    # between roof and underside, so a ray starting inside rock cannot miss it.
    origin = np.array([165.,135.,120.])
    down = np.array([0.,0.,-1.])
    levels = origin[2]-hits(scene['foundation574/rock00'],origin,down)
    floor, = levels[(levels>-10)&(levels<0)]
    bottom = min(origin[2]-hits(stone,origin,down))
    rows = [study(h,f,scene,n,threshold,out) for h in (720,1080)
            for f in ('approach-far.png','approach-near.png','berth-wide.png')]
    write(out/'section.json',dict(asset=archived['belt_mine/019'],
          centreColumn=dict(siteXY=origin[:2].tolist(),floorZ=float(floor),bottomZ=float(bottom),
                            embedM=float(floor-bottom)), slopeNormal=n.tolist(),
          planeOffsetSiteM=threshold,maxPlaneRetreatM=depth,views=rows,
          disposition='Stop this plane cut. Both fixed inbound views retain the full projected outer edge. The larger flat patch reads as a facet, and the stone is outside the berth view.',
          limits='Two-sided CPU triangle rays against station geometry, bridge bounds. No HUD, ship, shadow, AA or rendered replacement. Plane retreat measured along its normal, not collision clearance. Input images are ordinary MAIN665; packaged belt rows compared with MAIN692.'))
    for row in rows:
        print(Path(row['file']).parent.name,Path(row['file']).name,row.get('visibleStonePixels'),row.get('exposedPlanePixels'),row.get('lostStonePixels'))


if __name__=='__main__':
    main()

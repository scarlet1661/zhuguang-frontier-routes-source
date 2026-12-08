"""Reproject the native source photos into the two recorded views, preserving parallax."""
import numpy as np
from PIL import Image
from canopy_probe656 import get_views, intersect, out, read, read_panes, ref, ue_basis, view_rays, wall_faces, write, xyz
from berth_panels653 import surfaces
from hatch_review655 import project, zbuffer


def linear(v):
    return np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4)


def display(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, 12.92*v, 1.055*v**(1/2.4)-.055)


def clear_to_wall(starts, ends, hull):
    rays = ends - starts
    length = np.linalg.norm(rays, axis=1)
    rays /= length[:, None]
    # First cull triangles outside the aggregate segment bounds, then test each ray
    # against a triangle AABB before the more expensive two-sided intersection.
    low = np.minimum(starts.min(0), ends.min(0))
    high = np.maximum(starts.max(0), ends.max(0))
    selected = hull[((hull.max(1) >= low) & (hull.min(1) <= high)).all(1)]
    clear = np.ones(len(rays), dtype=bool)
    with np.errstate(divide='ignore', invalid='ignore'):
        inv = 1 / rays
        for tri in selected:
            a = (tri.min(0)-starts)*inv
            b = (tri.max(0)-starts)*inv
            near = np.minimum(a,b).max(1)
            far = np.maximum(a,b).min(1)
            keep = np.flatnonzero(clear & (far >= np.maximum(near,.01)) & (near < length))
            if len(keep):
                dist, _ = intersect(starts[keep], rays[keep], tri[None])
                clear[keep[dist < length[keep]-.01]] = False
    return clear


def main():
    folder = out/'720'
    source = read(folder/'phase-108.json')['presentationMetrics']['samples']
    originals = [folder/r['file'] for r in source]
    images = [np.asarray(Image.open(f).convert('RGB')) / 255. for f in originals]
    h, w, _ = images[0].shape
    camera = source[0]
    f = w*.5/np.tan(np.deg2rad(camera['fov']/2))
    tri = next(p[1] for p in read_panes() if p[0]=='part_01822')
    targets = wall_faces()
    hull, ids, roles, _ = surfaces()
    hull = hull[(ids != 'part_01822') & ~np.isin(roles, ['mat_0192','mat_0193'])]
    rows = []
    for path, view in get_views():
        x, y, ends, mirrors, cos, starts = view_rays(path, view, tri, targets)
        width, height = Image.open(path).size
        pose = dict(eye=view['eye'], rot=view['rotation'], fov=view['fov'])
        box = (x.min(), y.min(), x.max()+1, y.max()+1)
        glass_z = zbuffer(project(tri, pose, width, height), box)
        hull_z = zbuffer(project(hull, pose, width, height), box)
        keep = (glass_z >= hull_z)[y-box[1], x-box[0]]
        projected = len(x)
        clear = clear_to_wall(starts, ends, hull)
        from_probe = clear_to_wall(np.broadcast_to(xyz(camera['eye']), starts.shape), ends, hull)
        accepted = keep & clear & from_probe
        assert accepted.any()
        x, y, ends, cos = (value[accepted] for value in (x,y,ends,cos))
        loc = (ends-xyz(camera['eye'])) @ ue_basis(xyz(camera['rotation'])).T
        sx = np.floor(w/2+f*loc[:,1]/loc[:,0]).astype(int)
        sy = np.floor(h/2-f*loc[:,2]/loc[:,0]).astype(int)
        assert (loc[:,0]>0).all() and (sx>=0).all() and (sx<w).all() and (sy>=0).all() and (sy<h).all()
        on, off, restored = [im[sy,sx] for im in images]
        change = 255*np.minimum(np.abs(on-off).mean(1), np.abs(restored-off).mean(1))
        noise = 255*np.abs(on-restored).mean(1)
        confirmed = (change>6) & (change>3*noise)
        base = np.asarray(Image.open(path).convert('RGB')) / 255.
        # This sensitivity estimate starts with tonemapped photographs. It is not scene radiance.
        fresnel = (.04+.96*(1-cos)**5)[:,None]
        bg = linear(base[y,x])
        def blend(sample):
            return display((1-fresnel)*bg + fresnel*linear(sample))
        model_delta = 255*np.abs(blend(on)-blend(off)).mean(1)
        # In this native source frame only the left-hand hangar sign has bright white
        # lettering. Bound the region to the visible sign, and report its footprint.
        sign = (sx<310) & (sy>=312) & (sy<470) & (on.min(1)>180/255)
        dark = images[0][444:449,247:277].reshape(-1,3)
        sign_delta = 255*np.abs(blend(on)-blend(np.median(dark,axis=0))).mean(1)
        modeled = base.copy()
        modeled[y,x] = blend(on)
        label = path.parent.parent.name.lower()
        preview = out/f'{label}-cpu-estimate.png'
        Image.fromarray(np.uint8(np.rint(modeled*255))).save(preview)
        rows.append(dict(frame=ref(path), preview=ref(preview), rays=len(x), projected=projected,
            excludedForeground=int((~keep).sum()), excludedReflectedHull=int((keep & ~clear).sum()),
            excludedSourceHull=int((keep & clear & ~from_probe).sum()),
            toggleConfirmed=int(confirmed.sum()), realSourceDeltaP50P95=np.percentile(change,[50,95]).tolist(),
            estimatedPaneDeltaP50P95=np.percentile(model_delta,[50,95]).tolist(),
            brightSignSamples=int(sign.sum()),
            signBoundsXYXY=[int(x[sign].min()),int(y[sign].min()),int(x[sign].max()+1),int(y[sign].max()+1)] if sign.any() else None,
            estimatedSignContrastP50=float(np.median(sign_delta[sign])) if sign.any() else None,
            estimatedPaneChangeAbove6=int((model_delta>6).sum()), fresnelP50P95=np.percentile(fresnel,[50,95]).tolist()))
    write(out/'source-review.json',dict(sourcePhotos=[ref(p) for p in originals],views=rows,
          scope='Native isolated wall and repeat source photographs. CPU previews exclude known opaque K01 exterior source parts, assume a smooth dielectric F0=.04 and blend sRGB-decoded display RGB; omit untested occluders, pane textures, roughness, multiple reflection and Unreal tonemapping. No in-game glass change.'))
    for row in rows:
        print(row['rays'],row['toggleConfirmed'],row['estimatedPaneDeltaP50P95'],row['estimatedPaneChangeAbove6'])


if __name__ == '__main__':
    main()

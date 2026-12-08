"""Find a normal orbit that reflects an actually photographed bright sign, at the same radius."""
import numpy as np
from itertools import product
from PIL import Image
from canopy_measure656 import clear_to_wall, project, surfaces, zbuffer
from canopy_probe656 import L, get_views, out, read, read_panes, ref, ue_basis, view_rays, write, xyz


def main():
    source = out/'720/wall-present.png'
    photo = np.asarray(Image.open(source).convert('RGB'))
    src = read(out/'720/phase-108.json')['presentationMetrics']['samples'][0]
    axes = ue_basis(xyz(src['rotation']))
    h, w = photo.shape[:2]
    focal = w*.5 / np.tan(np.deg2rad(src['fov']/2))
    code = L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerHangarSigns.cpp'
    assert '{0,-2380,700},{0,1,0},620,124,{900,0,0}' in code.read_text('utf-8')
    # Infinite working plane; only points inside the actual 620 x 124 cm widget count.
    a,b,c,d = [[x,-2380,z] for x,z in [(-1e6,-1e6),(1e6,-1e6),(1e6,1e6),(-1e6,1e6)]]
    plane = [('sign', np.array([[a,b,c],[a,c,d]]))]
    tri = next(p[1] for p in read_panes() if p[0]=='part_01822')
    frame, base = get_views()[0]
    dst = np.array([-87.6,42.014,123.393])
    offset = xyz(base['eye'])-dst
    candidates = []
    for yaw,elevation in product(range(-20,21),range(-12,13,2)):
        ang = np.arctan2(offset[1],offset[0])+np.deg2rad(yaw)
        elev = np.arctan2(offset[2],np.hypot(*offset[:2]))+np.deg2rad(elevation)
        eye = dst + np.linalg.norm(offset)*np.array([np.cos(ang)*np.cos(elev),np.sin(ang)*np.cos(elev),np.sin(elev)])
        rot = xyz(base['rotation']) + [-elevation,yaw,0]
        cam = dict(base,eye='X=%f Y=%f Z=%f'%tuple(eye),rotation='P=%f Y=%f R=%f'%tuple(rot))
        x,y,ends,_,_,starts = view_rays(frame,cam,tri,plane)
        inside = (np.abs(ends[:,0]-900)<310) & (np.abs(ends[:,2]-700)<62)
        rel = (ends-xyz(src['eye'])) @ axes.T
        px = np.floor(w/2+focal*rel[:,1]/rel[:,0]).astype(int)
        py = np.floor(h/2-focal*rel[:,2]/rel[:,0]).astype(int)
        pos = np.flatnonzero(inside & (rel[:,0]>0) & (px>=0) & (px<310) & (py>=312) & (py<470))
        pos = pos[photo[py[pos],px[pos]].min(1)>180]
        if len(pos):
            candidates.append((len(pos),yaw,elevation,cam,x[pos],y[pos],starts[pos],ends[pos]))
    hull,ids,roles,_ = surfaces()
    hull = hull[(ids!='part_01822') & ~np.isin(roles,['mat_0192','mat_0193'])]
    best = None
    best_pixels = None
    for count,yaw,elevation,cam,x,y,starts,ends in sorted(candidates,key=lambda v:-v[0]):
        if best and count <= best['visibleBrightSamples']:break
        pose = dict(eye=cam['eye'],rot=cam['rotation'],fov=cam['fov'])
        box = (x.min(),y.min(),x.max()+1,y.max()+1)
        gz = zbuffer(project(tri,pose,w,h),box)
        hz = zbuffer(project(hull,pose,w,h),box)
        keep = (gz>=hz)[y-box[1],x-box[0]] & clear_to_wall(starts,ends,hull)
        if keep.any() and (best is None or keep.sum()>best['visibleBrightSamples']):
            best_pixels = (x[keep],y[keep])
            best=dict(yawOffset=yaw,elevationOffset=elevation,eye=cam['eye'],rotation=cam['rotation'],hfov=cam['fov'],
                visibleBrightSamples=int(keep.sum()),bounds=[int(x[keep].min()),int(y[keep].min()),int(x[keep].max()+1),int(y[keep].max()+1)])
    if best:
        mask = np.zeros((h,w),np.uint8)
        mask[best_pixels[1],best_pixels[0]] = 255
        path = out/'sign-rays.png'
        Image.fromarray(mask).save(path)
        best['mask']=ref(path)
    write(out/'next-orbit.json',dict(best=best,testedYawDeg=[-20,20,1],testedElevationDeg=[-12,12,2],source=ref(source),widget=ref(code),
        scope='CPU search of the photographed portion of the real lit sign. Orbit at existing radius. Native glass response unverified.'))
    print(best)


if __name__=='__main__':
    main()

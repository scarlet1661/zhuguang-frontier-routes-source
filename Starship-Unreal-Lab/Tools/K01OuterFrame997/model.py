"""Roll the actual upper corner of the inspection opening into its straight top rail."""
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01ShingleEdge996 import model as prior

a, io, key = prior.a, prior.io, prior.key
baseline = a.pump.ev / 'K01ShingleSeal996/model'
out = a.pump.ev / here.name / 'model'
depths = [-58., -2.4, 6.6, 9.]
sections = []
for inset_x, inset_z in [(18,10),(6.4,5.1),(3.3,3.0),(0,0)]:
    ring = a.shell.ring_scale(a.shell.mouth, inset_x, inset_z)
    sections.append([(x, a.shell.s.height(x,v)) for x,v in ring[[8,7,6,5]]])
sections = np.asarray(sections)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def rise(points):
    x,y,z = points.T
    d = y - a.form.base(x)
    coords = [np.interp(d, depths, sections[:,i,j]) for i in range(4) for j in range(2)]
    x0,z0,x1,z1,x2,z2,x3,z3 = coords
    slant = z1 + (z1-z0)*(x-x1)/(x1-x0)
    top = z2 + (z3-z2)*(x-x2)/(x3-x2)
    old = np.where(x<x1, slant, np.where(x<x2,z1+(z2-z1)*(x-x1)/(x2-x1),top))
    blend = 19.
    # Roll inward from the two stock tangent lines. Leave the recessed rear seating
    # surface in place and give the visible front of the fold one continuous contour.
    gap = np.abs(slant-top)
    target = np.minimum(slant,top)-np.maximum(blend-gap,0)**2/(4*blend)
    weight = smooth((d-3.1)/3.3)*smooth((24.-d)/12)
    weight *= smooth((13.-np.abs(z-old))/11.)*smooth((x+903.)/18)*smooth((-742.-x)/22.)
    return (target-old)*weight


def blend_corner_normals(tris):
    # The old slant and straight each carried a hard normal into their shared
    # vertex. Average the turned lip by corner angle, keeping the flat face of
    # the frame and the rear of the reveal in distinct smoothing groups.
    pts=tris[:,:,:3]
    d=pts[:,:,1]-a.form.base(pts[:,:,0])
    e0=io.norm(np.roll(pts,-1,axis=1)-pts)
    e1=io.norm(np.roll(pts,1,axis=1)-pts)
    fn=io.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]))
    angles=np.arccos(np.clip((e0*e1).sum(2),-1,1))
    face_group=np.digitize(d.mean(1),[-2.40,8.98])
    keys=np.column_stack((np.round(pts.reshape(-1,3),3),np.repeat(face_group,3)))
    _,ix=np.unique(keys,axis=0,return_inverse=True)
    sums=np.zeros((ix.max()+1,3))
    np.add.at(sums,ix,(fn[:,None,:]*angles[:,:,None]).reshape(-1,3))
    avg=io.norm(sums[ix]).reshape(pts.shape)
    weight=smooth((pts[:,:,0]+869)/12)*smooth((-798-pts[:,:,0])/13)
    weight*= (face_group==1)[:,None]
    tris[:,:,3:6]=io.norm(tris[:,:,3:6]*(1-weight[:,:,None])+avg*weight[:,:,None])


def split(pieces, axis, stations):
    for s in stations:
        result = []
        for poly in pieces:
            h = poly[:,axis]-s
            if h.min() >= -.001 or h.max() <= .001:
                result.append(poly)
                continue
            sides = [[],[]]
            for i,b in enumerate(poly):
                j = i-1
                if h[j]*h[i] < 0:
                    cut = poly[j] + h[j]/(h[j]-h[i])*(b-poly[j])
                    for side in sides:
                        side.append(cut)
                if h[i] <= 0: sides[0].append(b)
                if h[i] >= 0: sides[1].append(b)
            result.extend(np.asarray(side) for side in sides if len(side)>=3)
        pieces = result
    return pieces


def main():
    row = a.pump.read(baseline/'manifest.json')['parts'][key]
    f = baseline/row['fbx']
    assert sha256(f.read_bytes()).hexdigest()==row['sha256']
    pivot = np.array(row['pivotCm'])
    raw = io.source.batch_models(f,{key})[key]
    stock = io.read_surface(raw,100,pivot)
    faces = np.asarray(stock.faces)
    xyz = faces[:,:,:3]
    d = xyz[:,:,1]-a.form.base(xyz[:,:,0])
    x,z = xyz[:,:,0],xyz[:,:,2]
    selection = (x.min(1)<-745)&(x.max(1)>-904)&(z.min(1)<238)&(z.max(1)>126)
    selection &= (d.min(1)<24)&(d.max(1)>-30)&(np.arange(len(faces))<a.pump.read(baseline/'fit.json')['kept'])
    # Limit to faces of the existing pressed rail and its reveal, as located in the native frame.
    selection &= (np.arange(len(faces))>=6000)&(np.arange(len(faces))<12000)
    mesh = io.Surface()
    replaced = []
    for i in np.flatnonzero(selection):
        pieces = split([faces[i]],0,np.arange(-885.,-772.,2.5))
        pieces = split(pieces,2,np.arange(155.,222.,3.5))
        # Sample the curve through the thickness as well as along the sightline.
        pieces = [np.column_stack((p,p[:,1]-a.form.base(p[:,0]))) for p in pieces]
        pieces = [p[:,:-1] for p in split(pieces,-1,[3.1,4.15,5.25,6.4,7.6])]
        sizes = [len(p) for p in pieces]
        corners = np.concatenate(pieces).copy()
        pts = corners[:,:3].copy()
        dz = rise(pts)
        if np.max(np.abs(dz)) < .00015:
            continue
        grad = np.stack([(rise(pts+step)-rise(pts-step))/.04 for step in np.eye(3)*.02],axis=1)
        assert np.min(1.+grad[:,2])>.17
        corners[:,2] += dz
        n = corners[:,3:6].copy()
        n[:,2] /= (1.+grad[:,2])
        n[:,:2] -= grad[:,:2]*n[:,2,None]
        corners[:,3:6] = io.norm(n)
        for piece in np.split(corners,np.cumsum(sizes)[:-1]):
            mesh.add(piece,stock.slots[i])
        replaced.append(int(i))
    keep = np.flatnonzero(~np.isin(np.arange(len(faces)),replaced))
    assert len(replaced)>5
    # Snap sub-millimetre duplicate stations left by intersecting multiple cut planes.
    # UE welds these on import; retain just the faces which bound an actual area.
    dense = np.asarray(mesh.faces)
    p = dense[:,:,:3]
    edges = np.roll(p,-1,axis=1)-p
    lengths = np.linalg.norm(edges,axis=2)
    altitude = np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1)/lengths.max(1)
    good = (lengths.min(1)>.002)&(altitude>.001)
    curved=dense[good].copy()
    blend_corner_normals(curved)
    mesh.faces = list(curved)
    mesh.slots = list(np.asarray(mesh.slots)[good])
    added = len(mesh.faces)
    mesh.faces = list(faces[keep])+mesh.faces
    mesh.slots = list(np.asarray(stock.slots)[keep])+mesh.slots
    out.mkdir(parents=True,exist_ok=True)
    io.HERE=out
    io.ASSET=row['asset'].rsplit('/Meshes/',1)[0]
    io.ORIGINS[key]=pivot
    new=io.register(key,mesh,row['slotAssets'],list(raw['UV']),row['sha256'],{})
    dest=out/new['fbx']
    prior.last.prior.keep_corner_normals(dest,f,len(keep),keep)
    new['sha256']=sha256(dest.read_bytes()).hexdigest()
    actual=io.source.batch_models(dest,{key})[key]
    checked=io.read_surface(actual,100,pivot)
    assert np.array_equal(actual['N'].reshape(-1,3,3)[:len(keep)],raw['N'].reshape(-1,3,3)[keep])
    assert np.allclose(np.asarray(checked.faces)[:len(keep)],faces[keep],atol=.002,rtol=0)
    tiles=xyz[a.pump.read(baseline/'fit.json')['kept']:]
    frame_new=np.asarray(checked.faces)[len(keep):,:,:3]
    contacts=a.pump.tree(frame_new).overlap(a.pump.tree(tiles))
    old_contacts=a.pump.tree(xyz[replaced]).overlap(a.pump.tree(tiles))
    if contacts:
        raise RuntimeError(('upper rail touches tiles',len(contacts),len(old_contacts)))
    new['orientationWitnessesLocalCm']=(frame_new[[5,len(frame_new)//2,-4],0]-pivot).tolist()
    (out/'manifest.json').write_text(json.dumps({'parts':{key:new}},indent=2))
    stats=dict(centre=a.form.place(-836,196,5).tolist(),kept=len(keep),added=added,
               sourceFacesReformed=replaced,unchangedPlateTriangles=len(tiles),
               newPlateIntersections=len(contacts),oldPlateIntersections=len(old_contacts))
    (out/'fit.json').write_text(json.dumps(stats,indent=2))
    print('OUTER RAIL',len(replaced),added,len(keep),new['sha256'])

if __name__=='__main__':
    main()

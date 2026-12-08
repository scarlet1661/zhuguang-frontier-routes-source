"""Small berth-view study: two eave rails flanking the ore-bin ladder exit."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from shoulder_transit import art, evidence, scene


def main():
    family = art/'ART-WORLD-11-belt-mine-worksite-v1'
    ladder = family/'candidate-bin-access-ladder-p0'
    anchors = json.loads((ladder/'data/trial.json').read_bytes())
    walk = json.loads((family/'analysis-roof-walk-p0/data/roof-walk.json').read_bytes())
    out = evidence/'BinBridge637/ladder-exit-rail'
    out.mkdir(exist_ok=True)
    base = json.loads((evidence/'DriftCut719/whole-motherrock/desktop-stock/baseline.json').read_bytes())
    frame = base['resolutions']['720']['frames']['berth-wide.png']
    photo = evidence.parents[1]/frame['path']
    assert hashlib.sha256(photo.read_bytes()).hexdigest()==frame['sha256']
    rgb = np.array(Image.open(photo).convert('RGB'))
    sample = frame['sample']
    eye = np.array([float(k.split('=')[1]) for k in sample['siteCameraCm'].split()])/100
    cam = dict(eye=eye, basis=scene.ue_basis(*scene.rot(sample['rotation'])), fov=sample['fov'])
    roof = np.load(evidence/'Mouth620/bench/site.npz')['011']
    rim = np.unique(roof.reshape(-1,3).round(3), axis=0)
    rim = rim[(abs(rim[:,2]-26.05)<.01)&(rim[:,0]>75)]
    rim = rim[np.argsort(rim[:,1])]
    assert len(rim)==3
    xy = rim[:,:2]
    runs = np.diff(xy,axis=0)
    lengths = np.linalg.norm(runs,axis=1)
    along = runs/lengths[:,None]
    inward = np.stack((-along[:,1],along[:,0]),axis=1)
    # Recess posts from the eave. Intersect the two inset edges for a tidy corner.
    inset = .22
    corner = xy[1]+inset*(inward[0]+inward[1])/(1+inward[0]@inward[1])
    origin = np.array(anchors['wallFacePointXY'])
    turn = float((xy[1]-origin)@along[0])
    def rim_point(s):
        return corner+(s-turn)*along[int(s>turn)]

    def roof_z(p):
        # Highest actual roof triangle below each mounting plate.
        a=roof[:,0,:2]; u=roof[:,1,:2]-a; v=roof[:,2,:2]-a
        det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-9)
        q=p-a
        b=(q[:,0]*v[:,1]-q[:,1]*v[:,0])*inv
        c=(u[:,0]*q[:,1]-u[:,1]*q[:,0])*inv
        inside=(abs(det)>1e-9)&(b>=-1e-6)&(c>=-1e-6)&(b+c<=1.000001)
        z=roof[:,0,2]+b*(roof[:,1,2]-roof[:,0,2])+c*(roof[:,2,2]-roof[:,0,2])
        return float(z[inside].max())

    faces=[]; groups=[]
    def bar(a,b,width,height,group):
        a,b=np.asarray(a),np.asarray(b)
        n=b-a; n/=np.linalg.norm(n)
        side=np.cross(n,[0,0,1]) if abs(n[2])<.99 else np.array([0.,1.,0.])
        side*=width/(2*np.linalg.norm(side))
        up=np.cross(n,side);up*=height/(2*np.linalg.norm(up))
        corners=np.array([end+s*side+t*up for end in (a,b) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))])
        for i,j,k,l in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            faces.extend([corners[[i,j,k]],corners[[i,k,l]]]); groups.extend([group]*2)

    posts=[]
    for stations in ((-3.0,-1.87,-.74),(.74,1.73,2.72)):
        # A post at the outer corner would crowd the ladder. Bend the rail there instead.
        for s in stations:
            p=rim_point(s); z=roof_z(p)
            plate=np.r_[p,z]
            bar(plate-[0,0,.025],plate+[0,0,.045],.19,.19,'girder')
            bar(plate+[0,0,.045],plate+[0,0,1.05],.08,.08,'rail')
            posts.append(plate)
        joints=sorted(set(stations)|({turn} if stations[0]<turn<stations[-1] else set()))
        for s,t in zip(joints,joints[1:]):
            a,b=rim_point(s),rim_point(t)
            for h in (.54,1.035):
                bar(np.r_[a,roof_z(a)+h],np.r_[b,roof_z(b)+h],.075,.075,'rail')
    tri=np.array(faces)
    route=np.array([p[1:3] for p in walk['profile']])
    # Exact XY distance from the sampled centreline to each proposed block's projected footprint.
    def inside_distance(points, projected):
        best=np.full(len(points),np.inf)
        for hull in projected:
            a,b,c=hull
            area=np.cross(np.r_[b-a,0.],np.r_[c-a,0.])[2]
            signs=[]
            for p,q in zip(hull,np.roll(hull,-1,axis=0)):
                edge=q-p; offset=points-p
                fraction=np.clip((offset@edge)/max(edge@edge,1e-15),0,1)
                best=np.minimum(best,np.linalg.norm(offset-fraction[:,None]*edge,axis=1))
                signs.append(edge[0]*offset[:,1]-edge[1]*offset[:,0])
            if abs(area)>1e-9:
                best[np.all(np.array(signs)*np.sign(area)>=0,axis=0)]=0
        return float(best.min())
    clearance=inside_distance(route,tri[:,:,:2])
    assert clearance>.43/2 and all(roof_z(p[:2])==p[2] for p in posts)
    lines=['# Station metres, +Z up. Visual study.']
    for p in tri.reshape(-1,3): lines.append('v %.6f %.6f %.6f'%tuple(p))
    for i,group in enumerate(groups):
        if i==0 or group!=groups[i-1]: lines.append('g '+group)
        lines.append('f %d %d %d'%(i*3+1,i*3+2,i*3+3))
    (out/'bin011-exit-rails.obj').write_text('\n'.join(lines)+'\n',encoding='ascii')
    def obj(path):
        v=[]; polys=[]
        for line in path.read_text(encoding='ascii').splitlines():
            parts=line.split()
            if not parts: continue
            if parts[0]=='v':v.append([float(x) for x in parts[1:4]])
            elif parts[0]=='f':polys.append([v[int(x.split('/')[0])-1] for x in parts[1:]])
        return np.array(polys)
    points=obj(ladder/'obj/bin011-access-ladder.obj')
    bridge=obj(evidence/'BinBridge637/ore-bin-bridge.obj')
    # AABB disjointness is sufficient where the two structures have no overlapping cells.
    def nearby(source):
        low,high=source.min(axis=1),source.max(axis=1)
        return sum(int(((low <= face.max(0)).all(1)&(high >= face.min(0)).all(1)).sum()) for face in tri)
    potential={k:nearby(v) for k,v in [('ladder',points),('bridge',bridge)]}
    assert not any(potential.values()), potential
    _,owner,face=scene.raster(cam,[roof,bridge,points,tri],ss=2)
    # Estimate the existing dark metal response by direction from the visible ladder itself.
    def normals(v):
        n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        n[np.sum(n*(eye-v[:,0]),axis=1)<0]*=-1
        return n
    big=np.repeat(np.repeat(rgb,2,axis=0),2,axis=1)
    mask=owner==3
    # Exclude the mixed ladder silhouette pixels from the reference colour samples.
    known=np.asarray(Image.fromarray((owner==2).astype('uint8')).filter(ImageFilter.MinFilter(5)))!=0
    assert known.any()
    ln=normals(points)[face[known]]; colours=big[known]; new=normals(tri)
    for k in np.unique(face[mask]):
        dot=ln@new[k]; same=dot>max(.8,float(dot.max())-.08)
        tone=np.median(colours[same],axis=0) if same.any() else np.median(colours,axis=0)
        big[mask&(face==k)]=tone.astype('uint8')
    result=np.rint(big.reshape(720,2,1280,2,3).mean(axis=(1,3))).astype('uint8')
    Image.fromarray(result).save(out/'berth-preview-720.png')
    delta=np.abs(result.astype(int)-rgb.astype(int)).max(2)
    y,x=np.where(mask.reshape(720,2,1280,2).any(axis=(1,3)))
    review=dict(stock=str(photo),stockSHA=frame['sha256'],triangles=len(tri),postFeetSiteM=np.round(posts,3).tolist(),
                minimumXYDistanceToSampledRouteM=clearance,ladderExistingClearWidthM=.43,potentialAabbPairs=potential,
                visibleBox720=[int(x.min()),int(y.min()),int(x.max()),int(y.max())],coveredPixels720=len(x),
                pixelsChangingByMoreThan12=int((delta>12).sum()),scope='CPU photomontage over stock Shipping capture, sampled ladder metal, no new shadows. Visual-only and not installed.')
    (out/'review.json').write_text(json.dumps(review,indent=2),encoding='utf8')
    print(review)

if __name__=='__main__':
    main()

"""Can an arm between the MAIN675 anchor points hide the existing study's receiving mouth?"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pickup_material676 import e, game, photo, camera, xyz, ue_basis
from Detail512.check_hull_increment import segment_triangle
from transfer659_sight import site
from site_checks import hits


def main():
    folder=e/'Pickup675'
    feed=e/'FeedPocket629'
    anchor=game.read(folder/'anchors.json')['anchors']
    pivot=np.array(anchor['baseCentre']['siteM'])+[0,0,2]
    wrist=np.array(anchor['cuttingHeadContact']['siteM'])+[0,-1.2,0]
    s=camera(photo.parent)
    eye=xyz(s['siteCameraCm'])/100
    basis=ue_basis(xyz(s['rotation']))@ue_basis(xyz(s['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(s['fov']/2))
    ys,xs=np.mgrid[138:224,725:856]
    rays=basis[0]+(xs[...,None]+.5-640)/focal*basis[1]-(ys[...,None]+.5-360)/focal*basis[2]
    rays/=np.linalg.norm(rays,axis=2,keepdims=True)
    vertices=[]; groups=[]; faces=[]
    for line in (feed/'feed-pocket-concept.obj').read_text('ascii').splitlines():
        t=line.split()
        if t[:1]==['v']:vertices.append(list(map(float,t[1:4])))
        elif t[:1]==['g']:group=t[1]
        elif t[:1]==['f']:groups.append(group);faces.append([int(i)-1 for i in t[1:4]])
    depth=np.full(xs.shape,np.inf)
    owners=np.full(xs.shape,'',dtype='U12')
    triangles=np.asarray(vertices)[faces]
    for (a,b,c),group in zip(triangles,groups):
        n=np.cross(b-a,c-a)
        det=rays@n
        distance=np.divide((a-eye)@n,det,out=np.full_like(det,-1.),where=abs(det)>.000001)
        rel=eye+rays*distance[...,None]-a
        u=np.cross(rel,c-a)@n/(n@n);v=np.cross(b-a,rel)@n/(n@n)
        choose=(distance>0)&(distance<depth)&(u>=0)&(v>=0)&(u+v<=1)
        depth[choose]=distance[choose];owners[choose]=group
    with np.load(feed/'berth-wide.npz') as layer:
        exposed=layer['rgba'][ys,xs,3]>0
    masks={g:(owners==g)&exposed for g in ('chute','pocket')}
    # Distance of the first intersection with a radius-0.9 m capsule.
    def front(a,b):
        axis=b-a
        length=np.linalg.norm(axis);axis=axis/length
        offset=eye-a
        dr=rays-(rays@axis)[...,None]*axis
        perp=offset-(offset@axis)*axis
        aa=np.sum(dr*dr,axis=2);bb=dr@perp
        disc=bb**2-aa*((perp@perp)-.9**2)
        t=(-bb-np.sqrt(np.maximum(disc,0)))/aa
        axial=offset@axis+t*(rays@axis)
        distance=np.where((disc>=0)&(t>0)&(axial>=0)&(axial<=length),t,np.inf)
        for cap in (a,b):
            to=cap-eye
            along=rays@to
            chord2=.9**2-to@to+along**2
            cap_t=along-np.sqrt(np.maximum(chord2,0))
            distance=np.minimum(distance,np.where((chord2>=0)&(cap_t>0),cap_t,np.inf))
        return distance
    results={}
    scene,_,_=site()
    structures={g:triangles[np.array(groups)==g] for g in ('chute','pocket','frame')}
    structures.update(rockWall=scene['northWall'],rockFloor=scene['foundation574/rock00'])
    for off in (0,-5,5):
        mid=(pivot+wrist)/2+[off,0,0]
        nearest=np.minimum(front(pivot,mid),front(mid,wrist))
        lost=nearest<depth
        distances={g:round(float(min(segment_triangle(pivot,mid,tris).min(),segment_triangle(mid,wrist,tris).min())-.9),3)
                   for g,tris in structures.items()}
        results[str(off)]=dict(elbowSiteM=mid.tolist(),covered={g:int((lost&m).sum()) for g,m in masks.items()},
                               capsuleGapM=distances)
    data=dict(pivot=pivot.tolist(),wrist=wrist.tolist(),radiusM=.9,visibleSource={g:int(m.sum()) for g,m in masks.items()},
              offsetXM=results,baselineSHA=game.digest(photo),sourceSHA=game.digest(feed/'feed-pocket-concept.obj'),
              scope='720p berth. MAIN629 receiving chute and hopper. Visibility and surface clearances use two round-ended capsules only. Excludes motors, cutter head, hydraulics and motion.')
    # Leave room for the actual cutting head to span the last 2.6 m to the bite.
    wrist=np.array(anchor['cuttingHeadContact']['siteM'])+[0,-2.6,0]
    structure={name:triangles[np.array(groups)==name] for name in set(groups)}
    structures_near=np.concatenate([*structure.values(),*scene.values()])
    structures_near=structures_near[np.all((structures_near.max(1)>=[-182,97,-7])&(structures_near.min(1)<=[-160,117,17]),axis=1)]
    results=[]
    for dx in (-7,-5,-3,0,3,5,7):
        for my in (104,107,110):
            for mz in (4,7,10,13):
                mid=np.array([-171.+dx,my,mz])
                points=np.array([pivot,mid,wrist])
                lower,upper=points.min(axis=0)-3.,points.max(axis=0)+3.
                near=structures_near[np.all((structures_near.max(1)>=lower)&(structures_near.min(1)<=upper),axis=1)]
                clear=min(2.1,min(segment_triangle(a,b,near).min() for a,b in zip(points,points[1:]))-.9)
                if clear<=.05:continue
                lost=np.minimum(front(pivot,mid),front(mid,wrist))<depth
                cover={g:int((lost&m).sum()) for g,m in masks.items()}
                armLength=float(np.linalg.norm(np.diff(points,axis=0),axis=1).sum())
                results.append((max(cover[g]/masks[g].sum() for g in masks),armLength,mid.tolist(),cover,float(clear)))
    data['screenedAlternatives']=dict(tested=84,clear=len(results),radiusM=.9,wrist=wrist.tolist())
    if results:
        _,length,best,cover,clear=min(results)
        data['screenedAlternatives']['example']=dict(elbow=best,covered=cover,gapLowerBoundM=round(clear,3),lengthM=round(length,2))
        check=np.concatenate([np.linspace(pivot,best,13),np.linspace(best,wrist,13)[1:]])
        world=np.concatenate(list(scene.values()))
        seen=0
        for point in check:
            ray=point-eye
            length=np.linalg.norm(ray)
            distances=hits(world,eye,ray/length)
            if not distances.size or distances.min()>=length-.01:seen+=1
        data['screenedAlternatives']['example']['centrelineSightSamples']=[seen,len(check)]
        def project(p):
            z,x,y=basis@(np.array(p)-eye)
            return (640+focal*x/z,360-focal*y/z)
        im=Image.open(photo).convert('RGB')
        draw=ImageDraw.Draw(im)
        for group,colour in [('chute',(190,146,73)),('pocket',(178,128,60))]:
            for x,y in zip(xs[masks[group]],ys[masks[group]]):draw.point((int(x),int(y)),colour)
        line=[project(p) for p in (pivot,best,wrist)]
        draw.line(line,fill='#8ad8dc',width=2)
        for x,y in line:draw.ellipse((x-2,y-2,x+2,y+2),outline='white')
        draw.text((735,231),'青线：候选轴线   赭色：接料口 CPU 投影',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14),fill='white')
        im.save(folder/'arm-clearance-720.png')
    game.write(folder/'bare-arm-projection.json',data)
    print(data)


if __name__=='__main__':main()

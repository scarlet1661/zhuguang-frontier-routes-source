"""Measure the east casing from the camera, and the straight-out service space in front of it."""
from itertools import product
import json

import numpy as np
from PIL import Image, ImageDraw

from crusher703_review import digest
from crusher_turn_study import ray_hits
from left_face699 import evidence, mine_rows, read, site, ue_basis, xyz


def clip(poly, axis, limit, sign):
    if not len(poly):
        return poly
    result=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        da,db=sign*(a[axis]-limit),sign*(b[axis]-limit)
        if da>=0: result.append(a)
        if (da>=0)!=(db>=0): result.append(a+(b-a)*da/(da-db))
    return np.array(result)


def main():
    scene,_,_=site()
    folder=evidence/'Access698/normal/shipping/720/mine'
    capture=read(folder/'captures.json')
    shot,=[s for s in capture['samples'] if s['file']=='berth-wide.png']
    photo=folder/shot['file']
    assert digest(photo)==capture['images'][photo.name]
    rows=mine_rows('Access698')
    assert rows['belt_mine/002']['visualAsset'].endswith('/Connections577/Meshes/SM_W04_Mine_Crusher')
    eye=xyz(shot['siteCameraCm'])/100
    axes=ue_basis(xyz(shot['rotation']))
    lens=640/np.tan(np.deg2rad(shot['fov']/2))
    def project(points):
        q=(points-eye)@axes.T
        return np.stack((640+lens*q[...,1]/q[...,0],360-lens*q[...,2]/q[...,0]),axis=-1)

    # Pixel centres back-projected onto the plane. Reject samples off the finite casing.
    yy,xx=np.mgrid[95:232,87:143]
    rays=axes[0]+(xx[...,None]+.5-640)/lens*axes[1]-(yy[...,None]+.5-360)/lens*axes[2]
    targets=eye+(12.5-eye[0])/rays[...,0,None]*rays
    y,z=targets[...,1],targets[...,2]
    patch=(y>108)&(y<127)&(z>7)&(z<29)
    lo=np.minimum(eye,targets[patch].min(0))
    hi=np.maximum(eye,targets[patch].max(0))
    unique={}
    for k,t in scene.items():
        use=(t.max(1)>=lo-.001).all(1)&(t.min(1)<=hi+.001).all(1)
        unique[k]=t[use]
    for k in ('bridge637','ladder691'):
        a,b=np.array(rows['belt_mine/'+k]['boundsUeCm'])/100
        box=np.array(list(product(*zip(a,b))))
        assert np.min(((box-eye)@axes.T)[:,0])>0 and np.min(project(box)[:,0])>xx.max()+1
    tri=np.concatenate(list(unique.values()))
    labels=np.repeat(list(unique),[len(t) for t in unique.values()])
    visible=np.zeros(patch.shape,bool)
    visible[patch]=np.array(ray_hits(eye,targets[patch],tri,labels))=='clear'

    # The dimensions are a measurement template for the artist. Evaluate three adjacent
    # locations at the same elevation to separate camera occlusion from mechanical clearance.
    trials=[]
    for y0 in [109.,114.,119.]:
        y1,z0,z1=y0+4,13.,19.
        bounds=[(12.5,20.5),(y0,y1),(z0,z1)]
        near=[]
        for k,t in scene.items():
            mask=(t.max(1)>=np.array(bounds)[:,0]).all(1)&(t.min(1)<=np.array(bounds)[:,1]).all(1)
            for index in np.flatnonzero(mask):
                if t[index,:,0].max()<=12.500001:continue
                poly=t[index]
                for ax,(lower,upper) in enumerate(bounds):
                    poly=clip(clip(poly,ax,lower,1),ax,upper,-1)
                if len(poly):near.append((float(poly[:,0].min()-12.5),k,int(index)))
        for k in ('bridge637','ladder691'):
            a,b=np.array(rows['belt_mine/'+k]['boundsUeCm'])/100
            assert np.any((a>np.array(bounds)[:,1])|(b<np.array(bounds)[:,0]))
        m=(y>=y0)&(y<=y1)&(z>=z0)&(z<=z1)
        pix=m&visible
        corners=np.array([[12.5,a,b] for a,b in [(y0,z0),(y0,z1),(y1,z1),(y1,z0)]])
        projected=project(corners)
        hits=sorted(near)
        trials.append(dict(y=[y0,y1],z=[z0,z1],pixelsVisible=int(pix.sum()),pixelsBeforeOcclusion=int(m.sum()),
                           projectedCorners=projected.round(2).tolist(),widthPx=float(np.ptp(projected[:,0])),
                           heightPx=float(np.ptp(projected[:,1])),planePullTestM=8,
                           firstHit=dict(distanceM=round(hits[0][0],4),row=hits[0][1],triangle=hits[0][2]) if hits else None))
    out=evidence/'Crusher703'
    report=dict(photoSHA=digest(photo),x=12.5,templateMetres=[4,6],trials=trials,
                limits='Static plane translated along +X; no thickness, lift gear, worker, hinges or animation. Numbers describe the measurement template, not submitted art.')
    (out/'service-side-workspace.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    rgb=Image.open(photo).convert('RGB')
    wide=rgb.copy()
    ImageDraw.Draw(wide).rectangle((85,93,145,234),outline='#ffbc58',width=1)
    wide.save(out/'service-side-location-720.png')
    view=rgb.crop((68,70,160,243)).resize((276,519),Image.Resampling.NEAREST)
    draw=ImageDraw.Draw(view)
    for trial,color in zip(trials,['#ffbc58','#61ded3','#d1a5ff']):
        corners=[((x-68)*3,(v-70)*3) for x,v in trial['projectedCorners']]
        draw.line(corners+corners[:1],fill=color,width=2)
        y0,y1=trial['y']
        readable=visible&(y>=y0)&(y<=y1)&(z>=13)&(z<=19)
        for sy,sx in zip(yy[readable],xx[readable]):
            if (sx+sy)%4==0:
                draw.point(((sx-68)*3+1,(sy-70)*3+1),fill=color)
    view.save(out/'service-side-regions.png')
    print([(r['y'],r['pixelsVisible'],r['pixelsBeforeOcclusion'],r['firstHit']) for r in trials])


if __name__=='__main__':
    main()

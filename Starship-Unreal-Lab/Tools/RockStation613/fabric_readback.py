"""Measure visible photo repetition by following the true surface one and three UV periods."""
import sys
import numpy as np
from PIL import Image, ImageFilter
from rock_fabric import out, integrated, folder, game
from north_drift import ue_basis, xyz
from launch_channel import unpack

def correspondence(mesh,cam,rect,height):
    x,y,X,Y=rect
    width=height*16//9
    f=width*.5/np.tan(np.deg2rad(cam['fov']/2))
    eye=xyz(cam['siteCameraCm'])/100
    basis=ue_basis(xyz(cam['rotation']))@ue_basis(xyz(cam['siteRoot'].split('|')[1])).T
    tri=(mesh['tris'][:,:,[1,0,2]]/100-eye)@basis.T
    assert tri[:,:,0].min()>0
    mult=np.array([f,-f]); mid=np.array([width/2,height/2])
    projected=tri[:,:,1:]/tri[:,:,:1]*mult+mid
    sy,sx=np.mgrid[y:Y,x:X]
    depth=np.full(sx.shape,np.inf);ids=np.full(sx.shape,-1)
    candidates=np.flatnonzero(((projected.max(1)>[x,y])&(projected.min(1)<[X,Y])).all(1))
    for i in candidates:
        a,b,c=projected[i];ab=b-a;ac=c-a
        det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<1.e-7:continue
        u=((sx+.5-a[0])*ac[1]-(sy+.5-a[1])*ac[0])/det
        v=((sy+.5-a[1])*ab[0]-(sx+.5-a[0])*ab[1])/det
        inside=(u>=0)&(v>=0)&(u+v<=1)
        if not inside.any():continue
        z=1/((1-u-v)/tri[i,0,0]+u/tri[i,1,0]+v/tri[i,2,0])
        hit=inside&(z<depth);depth[hit]=z[hit];ids[hit]=i
    selected=(ids>=0)&(mesh['slots'][ids]==0)
    assert selected.mean()>.98,(rect,selected.mean())
    px,py,faces,z=sx[selected],sy[selected],ids[selected],depth[selected]
    points=np.stack([z,z*(px+.5-mid[0])/f,-z*(py+.5-mid[1])/f],axis=1)
    result={}
    # Both end samples stay on the same triangle and within the declared unoccluded patch.
    for periods in (1,3):
        pairs=[]
        for axis in range(2):
            delta=np.eye(2)[axis]*(periods/420.)
            step=np.zeros_like(points)
            for face in np.unique(faces):
                du=mesh['uv'][face,1:]-mesh['uv'][face,0]
                step[faces==face]=np.linalg.solve(du.T,delta)@(tri[face,1:]-tri[face,0])
            after=points+step
            xy=after[:,1:]/after[:,:1]*mult+mid-.5
            xx,yy=np.floor(xy).astype(int).T
            ok=(xx>=x)&(xx<X-1)&(yy>=y)&(yy<Y-1)
            eligible=np.flatnonzero(ok)
            ix=xx[ok]-x;iy=yy[ok]-y
            keep=np.ones(len(ix),bool)
            for dx,dy in ((0,0),(0,1),(1,0),(1,1)):keep&=ids[iy+dy,ix+dx]==faces[ok]
            take=eligible[keep]
            pairs.append((py[take],px[take],yy[take],xx[take],(xy[take]-np.floor(xy[take])).T))
        result[periods]=pairs
    return result

def metrics(file,rect,pairs):
    x,y,X,Y=rect
    with Image.open(file) as im:gray=im.convert('L')
    image=np.asarray(gray,float)
    small=np.asarray(gray.filter(ImageFilter.GaussianBlur(gray.height/240)),float)
    large=np.asarray(gray.filter(ImageFilter.GaussianBlur(gray.height/45)),float)
    high=image-small
    score={}
    for n,axes in pairs.items():
        stats=[]
        for p,q,v,u,(dx,dy) in axes:
            dest=(1-dx)*((1-dy)*high[v,u]+dy*high[v+1,u])+dx*((1-dy)*high[v,u+1]+dy*high[v+1,u+1])
            stats.append(round(float(np.corrcoef(high[p,q],dest)[0,1]),3))
        score[str(n)+' photo periods (u,v)']=stats
    region=np.s_[y:Y,x:X]
    return dict(photoCorrelation=score,grainRMS=round(float(high[region].std()),2),
                mediumRMS=round(float((small-large)[region].std()),2),mean=round(float(image[region].mean()),2))

def report(height):
    plan=game.read(out/'plan.json');mesh=unpack(folder/'SM_W14_MotherRock.fbx')
    old=integrated/str(height);new=out/str(height);name='approach-near.png'
    a=game.read(old/'captures.json');b=game.read(new/'captures.json')
    assert a['clientSha256']==b['clientSha256']
    for s,t in zip(a['samples'],b['samples'],strict=True):
        assert all(s[k]==t[k] for k in ('file','siteCameraCm','siteRoot','rotation','fov','exposure','sunRot','fillRot'))
        assert game.digest(new/s['file'])==b['images'][s['file']]
    cam=next(s for s in a['samples'] if s['file']==name)
    data={}
    for label,r in plan['regions1080'].items():
        rect=tuple(int(round(v*height/1080)) for v in r)
        pairs=correspondence(mesh,cam,rect,height)
        data[label]={'rect':rect,'original':metrics(old/name,rect,pairs),'candidate':metrics(new/name,rect,pairs)}
    result=dict(height=height,sameCameraExposureLightAndClient=True,baselineCaptureSHA=game.digest(old/'captures.json'),
                captureSHA=game.digest(new/'captures.json'),originals=b['images'],regions=data,testOnly=True)
    game.write(new/'surface-review.json',result)
    print(data)

if __name__=='__main__':
    if '--photo' in sys.argv:out=out/'photo'
    report(int(sys.argv[1]))

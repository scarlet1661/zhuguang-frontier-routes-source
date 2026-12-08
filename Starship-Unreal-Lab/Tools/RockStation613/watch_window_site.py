"""Locate a recessed watch window on the near wall without constructing the author's asset."""
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from beacon664_compare import evidence, lab, mine_rows, read, sha, ue_basis, unpack, write, xyz
from transfer659_sight import site

out = evidence/'WatchWindow682'
base = evidence/'Foreground665'


def scene_geometry():
    scene,lo,hi=site()
    row=mine_rows('Foreground665')['belt_mine/reuse00']
    refs=read(lab/'Docs/ArtContracts/ART-WORLD-11-crew-module-main616.json')['sources']
    fbx=lab.parent/refs['fbx0']['path']
    obj=lab.parent/refs['obj0']['path']
    assert sha(fbx)==refs['fbx0']['sha256'] and sha(obj)==refs['obj0']['sha256']
    assert row['forcedLod']==1 and 'visualAsset' not in row and row['scale']==1
    mesh=unpack(fbx)
    current=(mesh['tris'][:,:,[1,0,2]]@np.array([row[k+'AxisUe'] for k in 'xyz'])+row['locationUeCm'])/100
    names=[]
    for line in obj.read_text('utf8').splitlines():
        if line.startswith('g '): group=line[2:]
        elif line.startswith('f '): names.append(group)
    assert len(names)==len(current)
    del scene['reuse00']
    for g in set(names):
        scene['cabin/'+g]=current[np.asarray(names)==g]
    # Current foreground repair changes vertex normals only. Use the bridge's
    # enclosing box conservatively and explicitly verify it never wins a ray.
    corners=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
    quads=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    scene['bridge bounds']=corners[[f for a,b,c,d in quads for f in ((a,b,c),(a,c,d))]]
    return np.concatenate(list(scene.values())),np.repeat(list(scene),[len(t) for t in scene.values()])


def measure(shot,photo,geometry,names,wall,rect):
    eye=xyz(shot['siteCameraCm'])/100
    basis=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    im=Image.open(photo).convert('RGB')
    w,h=im.size
    f=w/2/np.tan(np.deg2rad(shot['fov']/2))
    x,y0,y1,z0,z1=rect
    corners=np.array([[x,y,z] for y,z in ((y0,z0),(y1,z0),(y1,z1),(y0,z1))])
    proj=(corners-eye)@basis.T
    pix=[w/2,h/2]+f*proj[:,1:]*[1,-1]/proj[:,:1]
    lx,ty=np.floor(pix.min(0)).astype(int);rx,by=np.ceil(pix.max(0)).astype(int)
    assert 0<=lx<rx<=w and 0<=ty<by<=h
    yy,xx=np.mgrid[ty:by,lx:rx]
    rays=basis[0]+(xx[...,None]+.5-w/2)/f*basis[1]-(yy[...,None]+.5-h/2)/f*basis[2]
    wall_dist=(x-eye[0])/rays[:,:,0]
    plane=eye+wall_dist[:,:,None]*rays
    def inside(p):
        return (p[:,:,1]>=y0)&(p[:,:,1]<=y1)&(p[:,:,2]>=z0)&(p[:,:,2]<=z1)
    footprint=inside(plane)
    depth=np.full(footprint.shape,np.inf)
    first=np.full(footprint.shape,'',dtype='U28')
    points=(geometry-eye)@basis.T
    d,a,b=points.transpose(2,0,1)
    possible=(d.max(1)>0)&(d.min(1)<=wall_dist.max()+.01)
    for test in (a*f-(lx-w/2)*d,(rx-w/2)*d-a*f,b*f-(h/2-by)*d,(h/2-ty)*d-b*f):
        possible &= test.max(1)>=0
    for tri,name in zip(geometry[possible],names[possible],strict=True):
        p,q,r=tri
        e1,e2=q-p,r-p
        n=np.cross(e1,e2)
        norm2=n@n
        if norm2<1e-14: continue
        den=rays@n
        t=np.divide((p-eye)@n,den,out=np.full_like(den,-1.),where=abs(den)>1e-10)
        delta=eye+rays*t[:,:,None]-p
        u=np.cross(delta,e2)@n/norm2
        v=np.cross(e1,delta)@n/norm2
        hit=(t>0)&(t<depth)&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
        depth[hit]=t[hit]; first[hit]=name
    visible=footprint&(first==wall)&(abs(depth-wall_dist)<.01)
    assert not np.any((first=='bridge bounds')&footprint)
    assert np.all(np.isfinite(depth[footprint]))
    back=eye+rays*((x-1.-eye[0])/rays[:,:,0])[:,:,None]
    back_visible=visible&inside(back)
    lum=np.asarray(im)[yy[visible],xx[visible]]@[.2126,.7152,.0722]
    mask=np.zeros((h,w),np.uint8)
    mask[yy[visible],xx[visible]]=255
    return dict(pixelQuad=pix.round(2).tolist(),projected=int(footprint.sum()),visibleWall=int(visible.sum()),
        firstHitCounts=dict(Counter(first[footprint].tolist())), hypotheticalOneMetreRevealPx=int((visible&~back_visible).sum()),
        hypotheticalBackWallPx=int(back_visible.sum()),wallLumaP10P50P90=np.percentile(lum,[10,50,90]).round(1).tolist() if lum.size else []),mask


def main():
    out.mkdir(exist_ok=True)
    geometry,names=scene_geometry()
    rects={'lower':('cabin/body',[-68,81,95,10.5,15.5]),'upper':('cabin/top',[-70,86,98,20,23.8]),
           'opening':('cabin/body',[-68,84.4,91.6,11.9,14.1])}
    review=read(base/'normal/visual-review.json')['images']
    views={}
    for height in (720,1080):
        folder=base/f'terminal/shipping/{height}'
        for s in read(folder/'phase-108.json')['presentationMetrics']['samples']:
            if s['file'] not in ('berth-wide.png','approach-near.png'):continue
            key=f'{height}-{Path(s["file"]).stem}'
            p=folder/s['file']
            assert sha(p)==next(r['sha256'] for r in review if r['height']==height and r['state']==p.stem)
            views[key]={'source':str(p),'sha256':sha(p)}
            frame=Image.open(p).convert('RGB')
            draw=ImageDraw.Draw(frame)
            for tag,(wall,rect) in rects.items():
                rec,mask=measure(s,p,geometry,names,wall,rect)
                views[key][tag]=rec
                if tag=='lower': Image.fromarray(mask).save(out/(key+'-visible-wall.png'))
                colour={'lower':'#54dddb','upper':'#ffb951','opening':'#ffffff'}[tag]
                pts=[tuple(row) for row in rec['pixelQuad']]
                draw.line(pts+[pts[0]],fill=colour,width=1)
            if height==720:
                font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
                draw.rectangle((14,642,483,699),fill='#17242b')
                draw.text((24,649),'实拍上的测位框 · 未安装观察窗',font=font,fill='white')
                draw.text((24,674),'青色为下层舱壁',font=font,fill='#54dddb')
                draw.text((164,674),'橙色为上层舱壁',font=font,fill='#ffb951')
                draw.text((304,674),'白框为候选窗尺寸',font=font,fill='white')
                frame.save(out/(key+'-locations.png'))
    write(out/'siting.json',dict(wallPatchesSiteMetres=rects,views=views,
          scope='CPU projection on verified Shipping frames; site triangles, excluding player, HUD and post-process. Reveal assumes perpendicular sides and a back face 1 m inside an empty opening.'))
    for k,v in views.items():
        print(k,[(r,v[r]['visibleWall'],v[r]['projected'],v[r]['hypotheticalOneMetreRevealPx'],v[r]['firstHitCounts']) for r in rects])

if __name__=='__main__':
    main()

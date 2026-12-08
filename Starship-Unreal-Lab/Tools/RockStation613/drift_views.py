"""CPU cut-study views; game camera, no ship, HUD or photometric prediction."""
import numpy as np
from PIL import Image,ImageDraw
from views import text
from north_drift import ue_basis,xyz,OUT,cameras


def render(geometry, camera, *, face_ids_for=None):
    width,height=1280,720
    eye=xyz(camera['siteCameraCm'])/100
    basis=ue_basis(xyz(camera['rotation'])) @ ue_basis(xyz(camera['siteRoot'].split('|')[1])).T
    focal=width*.5/np.tan(np.deg2rad(camera['fov']*.5))
    depth=np.full((height,width),np.inf)
    image=np.empty((height,width,3),dtype=np.uint8)
    image[:]=(20,26,33)
    id_buffer=np.zeros((height,width),dtype=np.int32 if face_ids_for else np.uint8)
    def raster(p,colour,mat):
        xy=p[:,1:]/p[:,:1]*[focal,-focal]+[width/2,height/2]
        low=np.maximum(0,np.floor(xy.min(0))).astype(int)
        high=np.minimum([width,height],np.ceil(xy.max(0))+1).astype(int)
        if (low>=high).any():return
        a,b,c=xy;ab=b-a;ac=c-a
        det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<.0001:return
        y,x=np.ogrid[low[1]:high[1],low[0]:high[0]]
        dx=x+.5-a[0];dy=y+.5-a[1]
        u=(dx*ac[1]-dy*ac[0])/det;v=(dy*ab[0]-dx*ab[1])/det
        iz=(1-u-v)/p[0,0]+u/p[1,0]+v/p[2,0]
        z=np.divide(1,iz,out=np.full_like(iz,np.inf),where=iz>0)
        seg=np.s_[low[1]:high[1],low[0]:high[0]]
        test=(u>=0)&(v>=0)&(u+v<=1)&(z<depth[seg])
        depth[seg][test]=z[test];image[seg][test]=colour;id_buffer[seg][test]=mat
    for name,tris in geometry.items():
        base=([116,107,91] if name in ('613 shell','combined','005','006','007') or name in [str(i).zfill(3) for i in range(13,20)] else
              [161,136,87] if name in ('000','003','010','011','012') else
              [72,111,117] if name in ('berth','008','009') else [118,127,126])
        camera_tri=(tris-eye)@basis.T
        for index,(tri,p) in enumerate(zip(tris,camera_tri)):
            if p[:,0].max()<=.25:continue
            face=name=='workingface' or (name=='combined' and abs(tri[:,1]-194).max()<1e-4 and np.all(tri[:,0]<-90))
            n=np.cross(tri[1]-tri[0],tri[2]-tri[0]); length=np.linalg.norm(n)
            if length<1e-8:continue
            n/=length
            if n@(eye-tri.mean(0))<0:n=-n
            light=.50+.46*max(0,n@np.array([.48,-.61,.63]))
            colour=np.clip(np.array([241,154,78] if face else base)*light,0,255).astype(np.uint8)
            mat=(index+1 if name==face_ids_for else 0) if face_ids_for else (2 if face else 1)
            if p[:,0].min()>.25:
                raster(p,colour,mat)
            else:
                clipped=[]
                for i in range(3):
                    a,b=p[i-1],p[i]
                    if (a[0]>.25)!=(b[0]>.25):clipped.append(a+(.25-a[0])/(b[0]-a[0])*(b-a))
                    if b[0]>.25:clipped.append(b)
                for i in range(1,len(clipped)-1):
                    raster(np.array([clipped[0],clipped[i],clipped[i+1]]),colour,mat)
    return Image.fromarray(image),id_buffer if face_ids_for else int((id_buffer==2).sum())


def present(old,new):
    cam=cameras()['berth-wide']
    before,n0=render(old,cam)
    after,n1=render(new,cam)
    page=Image.new('RGB',(1440,670),'#121a20');d=ImageDraw.Draw(page)
    text(d,(28,18),'从泊位回望北侧采巷',31,bold=True)
    text(d,(30,65),'普通客户端靠泊机位重建  /  CPU 几何对照  /  橙色标示工作面',18,'#aabbbc')
    for img,offset,title,note in ((before,28,'原案 · 采巷在破碎机正后方','旧主岩和门架遮住巷底。'),(after,742,'西侧斜巷 · 保留门架和破碎机','透过门架可以看到巷底，入口接北平台。')):
        text(d,(offset,105),title,23,bold=True)
        page.paste(img.resize((670,377),Image.Resampling.LANCZOS),(offset,149))
        text(d,(offset,550),note,19,'#e3e5d9')
    text(d,(29,622),'同机位、同尺寸、同示意光。飞船、HUD、岩石材质和真实曝光留待客户端验收。',18,'#adbec0')
    page.save(OUT/'north-drift-berth-comparison.png')
    return n0,n1


def plan_view(original,refined,cap):
    im=Image.new('RGB',(1260,870),'#142027');d=ImageDraw.Draw(im)
    def px(x,y):return (int(637+x*3.48),int(976-y*3.48))
    def outline(tris,color,w=2):
        for tri in tris:
            pts=[]
            for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                if (a[2]<14)!=(b[2]<14):pts.append(a+(14-a[2])/(b[2]-a[2])*(b-a))
            if len(pts)==2:d.line([px(*p[:2]) for p in pts],fill=color,width=w)
    # Include only the north operating area, not the other end of the asteroid.
    outline(original['007'],'#706c64')
    outline(refined[(refined[:,:,1].min(1)<245)&(refined[:,:,1].max(1)>129)&(refined[:,:,0].min(1)<150)],'#b8a78b')
    for tag in ('000','001','002','003','004','reuse00','reuse01','reuse03'):
        tris=original[tag]
        for t in tris:d.polygon([px(*p[:2]) for p in t],fill='#38545b')
    pts=[(-78-.7*(y-150),y) for y in (139,194)]
    for a,b in zip(np.linspace(0,1,13)[::2],np.linspace(0,1,13)[1::2]):
        q,r=np.array(pts);d.line([px(*(q+a*(r-q))),px(*(q+b*(r-q)))],fill='#eaa55d',width=3)
    d.line([px(cap[0,0],194),px(cap[1,0],194)],fill='#f5ae64',width=5)
    x0,y0=px(-78-.7*(139-150),139)
    d.line([px(-102,139),px(139,139)],fill='#6da5a6',width=2)
    def label(pos,target,s):
        x,y=pos;tx,ty=px(*target)
        d.line([(x+8,y+31),(x+22,y+43),(tx,ty)],fill='#c5bfa2',width=2)
        text(d,(x,y),s,20,'#f7ead0',True)
    d.rectangle((0,0,1260,121),fill='#142027')
    text(d,(38,26),'北侧采区   /   斜巷如何接回站台',33,bold=True)
    text(d,(40,82),'站点平面，朝北向上  ·  岩面轮廓取局部高度 +14 m 的真实三角切线',19,'#b8c8c5')
    label((63,134),(-109,194),'新工作面')
    label((38,399),(-70,139),'岩台与北平台齐平')
    label((789,383),(0,118),'现有破碎机')
    label((809,589),(8,75),'现有装船门架')
    d.rectangle((0,799,1260,870),fill='#142027')
    text(d,(34,813),'灰线为原主岩，米色为切开后的岩壁。工程只在副本试切，单位为米。',18,'#bfceca')
    im.save(OUT/'north-drift-plan.png')

"""Orthographic grey-model contact sheets rasterized directly from the exported model corners."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from assets import OUT, DOOR

DATA=np.load(OUT/"surfaces.npz")
FITTED=np.load(OUT/"face-fit/surfaces.npz")
DIR=OUT/"review"
DIR.mkdir(exist_ok=True)
FONT="C:/Windows/Fonts/msyh.ttc"
def font(px):return ImageFont.truetype(FONT,px)

def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-10)

def raster(tris,colors,target,eye,span,w,h):
    # Orthographic projection, per-pixel depth and normals. Soft key plus a geometric
    # shadow buffer give relief and seams their real occlusion in an untextured model.
    def project(direction,width,height,center,size):
        eye=unit(np.asarray(direction,float))
        side=unit(np.cross([0,0,1.],eye))
        up=np.cross(eye,side)
        basis=np.array([side,up,eye])
        world=tris[:,:,:3]-center
        q=world@basis.T
        q[:,:,0]=q[:,:,0]*width/size+width/2
        q[:,:,1]=-q[:,:,1]*width/size+height/2
        return q,basis
    def draw(q,width,height,shade=None):
        depth=np.full((height,width),-np.inf,np.float32)
        img=np.zeros((height,width),np.float32)
        for i,f in enumerate(q):
            left,top=np.maximum(np.floor(f[:,:2].min(0)),0).astype(int)
            right,bottom=np.minimum(np.ceil(f[:,:2].max(0)),[width-1,height-1]).astype(int)
            if left>right or top>bottom:continue
            a,b,c=f;v=b[:2]-a[:2];u=c[:2]-a[:2]
            det=v[0]*u[1]-v[1]*u[0]
            if abs(det)<1.e-6:continue
            ys,xs=np.ogrid[top:bottom+1,left:right+1]
            xx=xs+.5-a[0];yy=ys+.5-a[1]
            s=(xx*u[1]-yy*u[0])/det;t=(v[0]*yy-v[1]*xx)/det
            z=a[2]+s*(b[2]-a[2])+t*(c[2]-a[2])
            d=depth[top:bottom+1,left:right+1]
            keep=(s>=-1.e-5)&(t>=-1.e-5)&(s+t<=1.00001)&(z>d)
            if not np.any(keep):continue
            d[keep]=z[keep]
            if shade is not None:
                light,shadow,sq=shade
                sk=s[keep,None];tk=t[keep,None]
                n=tris[i,0,3:6]+sk*(tris[i,1,3:6]-tris[i,0,3:6])+tk*(tris[i,2,3:6]-tris[i,0,3:6])
                n=unit(n)
                a,b,c=sq[i]
                lp=a+sk*(b-a)+tk*(c-a)
                sx,sy=np.clip(lp[:,:2].astype(int),0,shadow.shape[0]-1).T
                ndotl=np.maximum(n@light,0)
                bias=span*(.003+np.minimum(.055,.0018/np.maximum(ndotl,.025)))
                in_shadow=shadow[sy,sx]>lp[:,2]+bias
                diffuse=np.maximum(n@light,0)*np.where(in_shadow,.32,1.)
                glint=np.maximum(n@unit(light+unit(np.array(eye,float))),0)**18
                img[top:bottom+1,left:right+1][keep]=colors[i]*(.39+.58*diffuse)+28*glint
        return depth,img
    colors=np.array(colors)
    light=unit(np.asarray(eye,dtype=float)*.45+np.array([-.44,.20,.96]))
    size=850
    sq,_=project(light,size,size,target,span*1.65)
    shadow,_=draw(sq,size,size)
    q,_=project(eye,w,h,target,span)
    depth,img=draw(q,w,h,(light,shadow,sq))
    bg=np.empty((h,w,3),np.uint8)
    bg[:]=[38,41,44]
    vis=np.isfinite(depth)
    bg[vis]=np.clip(img[vis],0,255).astype(np.uint8)[:,None]
    return Image.fromarray(bg)

def get(keys,prefix="new"):
    f=[];c=[]
    for key,albedo in keys.items():
        name=prefix+"_"+key
        data=FITTED[name] if name in FITTED else DATA[name]
        f.extend(data);c.extend([albedo]*len(data))
    return np.asarray(f),np.asarray(c)

def make():
    a={"part_02467":152,**{f"part_{i:05d}":188 for i in range(2468,2473)}}
    b={"part_02488":184,"part_02492":116,"part_02494":200,"part_01901":192}
    c={DOOR:175}
    groups=[
        ("A  红隼  ·  尾部散热器",a,[-937.5,0,371.5],362,
         [("后斜",[-1,.62,.74]),("俯视",[-.16,.005,1.]),("侧斜",[.63,1,.40])]),
        ("B  红隼  ·  右舷检修盖",b,[-602,530,96],575,
         [("侧视",[0,1,.17]),("从船尾看",[-.56,1,.55]),("从船头看",[.52,1,.18])]),
        ("C  雪鸮  ·  前货门",c,[-390,-471,86],550,
         [("外侧",[-.05,-1,.17]),("门皮斜视",[.82,-1,.45]),("内侧",[.28,1,.16])])]
    panel=Image.new("RGB",(1476,910),"#171b1d");draw=ImageDraw.Draw(panel)
    draw.text((22,14),"外壳三项  /  实际网格灰模",font=font(25),fill="white")
    y=59
    for name,group,center,span,angles in groups:
        draw.text((23,y),name,font=font(19),fill="#dce4e7")
        tr,colors=get(group)
        for j,(label,direction) in enumerate(angles):
            # Local framing for the shoulder. Geometry outside it is still included in depth.
            im=raster(tr,colors,np.array(center),direction,span,475,212)
            x=22+j*485
            panel.paste(im,(x,y+31))
            draw.text((x+9,y+35),label,font=font(15),fill="#f0f0f0",stroke_width=2,stroke_fill="#272a2a")
        y+=274
    panel.save(DIR/"grey-three-angles.png")

if __name__=="__main__":make()

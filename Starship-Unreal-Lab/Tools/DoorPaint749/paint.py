"""Bake the generated enamel into the existing UV islands of the C-03 front door."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / "Automation/Evidence/DoorPaint749"
OUT = ROOT / "finish"
BASE = LAB / "Automation/Evidence/Exterior748"
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import model

NAME = "SM_C03_CargoDoor_Fore"
FBX = BASE/"face-fit/fbx"/(NAME+".fbx")
SOURCE = ROOT/"source/Enamel-ImageGen.png"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ownership(size):
    mesh=model.source.batch_models(FBX)[NAME]
    faces=np.asarray(model.read_surface(mesh,100,np.zeros(3)).faces)
    occupied=np.zeros((size,size),dtype=bool)
    front=np.zeros_like(occupied)
    points=np.zeros((size,size,2),np.float32)
    conflict=0
    for f in faces:
        uv=f[:,6:8]*[size,-size]+[-.5,size-.5]
        x0,y0=np.maximum(np.ceil(uv.min(0)).astype(int),0)
        x1,y1=np.minimum(np.floor(uv.max(0)).astype(int),size-1)
        if x0>x1 or y0>y1:continue
        a,b=uv[1]-uv[0],uv[2]-uv[0]
        det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<1e-7:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1]
        dx,dy=xx-uv[0,0],yy-uv[0,1]
        s,t=(dx*b[1]-dy*b[0])/det,(a[0]*dy-a[1]*dx)/det
        valid=(s>=-1e-7)&(t>=-1e-7)&(s+t<=1+1e-7)
        ys,xs=yy[valid],xx[valid]
        if not len(xs):continue
        outward=np.cross(f[1,:3]-f[0,:3],f[2,:3]-f[0,:3])
        outer=outward[1]/np.linalg.norm(outward)<-.58 and f[:,4].mean()<-.65
        conflict+=int(np.count_nonzero(occupied[ys,xs]&(front[ys,xs]!=outer)))
        occupied[ys,xs]=True
        front[ys,xs]=outer
        if outer:
            xyz=f[0,:3]+s[valid,None]*(f[1,:3]-f[0,:3])+t[valid,None]*(f[2,:3]-f[0,:3])
            points[ys,xs]=xyz[:,[0,2]]
    assert conflict==0 and 13000 < front.sum() < 16000
    return occupied,front,points


def bleed(front,protected,points):
    # Copy edge values into empty atlas gutters; each internal or rear-face texel is protected.
    seen=front.copy()
    for _ in range(4):
        old=seen.copy()
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
            found=np.roll(old,(dy,dx),axis=(0,1)) & ~seen & ~protected
            if dy==1:found[0]=False
            if dy==-1:found[-1]=False
            if dx==1:found[:,0]=False
            if dx==-1:found[:,-1]=False
            ys,xs=np.nonzero(found)
            points[ys,xs]=points[ys-dy,xs-dx]
            seen[ys,xs]=True
    return seen


def sample(grid,u,v):
    x=np.clip(u,0,1)*(grid.shape[1]-1)
    y=np.clip(v,0,1)*(grid.shape[0]-1)
    i,j=x.astype(int),y.astype(int)
    k,l=np.minimum(i+1,grid.shape[1]-1),np.minimum(j+1,grid.shape[0]-1)
    fx,fy=x-i,y-j
    if grid.ndim==3:fx,fy=fx[:,None],fy[:,None]
    return (grid[j,i]*(1-fx)+grid[j,k]*fx)*(1-fy)+(grid[l,i]*(1-fx)+grid[l,k]*fx)*fy


def build():
    assert sha(SOURCE)=="d73cd51cd1cadc619018b25feab22092f49e637db1236f0030f6d5baf7b9c65c"
    assert sha(FBX)=="585fc94ecd201eecd08e3df9a90a1a4ee0c667587b04d69ba13f5f2bee133a4e"
    previous=json.loads((LAB/"Automation/Evidence/Surface514/p20-textures.json").read_bytes())
    refs={key:Path(previous["package"])/rel for key,rel in previous["maps"].items()}
    for k,v in refs.items():assert sha(v)==previous["textureSHA256"][previous["maps"][k]]
    bc0=np.array(Image.open(refs["BaseColor"]).convert("RGB"))
    orm0=np.array(Image.open(refs["ORM"]).convert("RGB"))
    size=bc0.shape[0]
    assert bc0.shape==orm0.shape==(2048,2048,3)
    occupied,face,points=ownership(size)
    mask=bleed(face,occupied&~face,points)
    indices=np.where(mask)
    x,z=points[indices].T
    u=(x+530)/280
    v=(201-z)/225
    im=Image.open(SOURCE).convert("RGB")
    sampled=np.asarray(im.resize((174,144),Image.Resampling.LANCZOS),dtype=float)
    su,sv=np.clip(u,0,1),.04+.88*np.clip(v,0,1)
    generated=sample(sampled,su,sv)
    low_grid=np.asarray(Image.fromarray(sampled.astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)),float)
    low=sample(low_grid,su,sv)
    source_mid=np.median(sampled.reshape(-1,3),axis=0)
    field=generated-source_mid
    luma=field@np.array([.2126,.7152,.0722])
    present=bc0[indices].astype(float)
    masks=orm0[indices].astype(float)
    # Preserve the body colour at ship scale and keep the generated pigment at close range.
    # Broad variation had made the first Shipping capture read as chalked-over paint.
    pigment=.65*(low-source_mid)+1.25*(generated-low)
    colour=present+np.array([-2.,-.5,1.])+pigment
    rough=np.clip(masks[:,1]+4+.95*luma,0,255)
    metal=masks[:,2].copy()
    # MAIN748's pressed return runs from z=-8 to +20, inside the leaf's closing edge.
    # The leaf hinges along the top. Its bindings have no individual external latch
    # markers. The two short contact patches are placed on the lower closing edge.
    def spot(cx,cz,rx,rz,tilt=0):
        return np.exp(-((x-cx)/rx)**2-((z-cz-tilt*(x-cx))/rz)**2)
    first=spot(-468,-13.4,9.0,3.5,.06)
    second=spot(-315,-13.4,8.0,3.1,-.08)
    fold=np.maximum.reduce([spot(-456,8.4,24,2.8,.026),spot(-361,9.1,19,2.2,-.018),
                            spot(-310,7.4,12,2.6,.055)])
    contacts=np.maximum(first,second)
    polish=np.maximum(contacts*.94,fold*.69)
    colour-=polish[:,None]*np.array([18,18,16])
    rough-=polish*43
    # Use a scan of actual chipped stipple from the lower strip of the generated enamel
    # for edge breakup. Smooth broad burnishing survives the normal-distance mip.
    raw=np.asarray(im,dtype=float)
    chroma=raw[:,:,0]-raw[:,:,2]
    residual=np.abs(raw[:,:,1]-np.asarray(im.filter(ImageFilter.GaussianBlur(3)),float)[:,:,1])
    lower=chroma[int(.928*len(raw)):]
    chips=np.clip((lower-np.median(chroma)+.5*residual[int(.928*len(raw)):] - 3)/9,0,1)
    chip=sample(chips,np.mod((x+560)/82,1),np.mod((z+21)/7,1))
    # Two isolated rubbed seats and intermittent runs on the projecting fold.
    grit=np.clip((luma+3)/8,0,1)
    core=np.clip((polish-.14)/.71,0,1)
    primer=np.clip(core*(.27+.53*chip+.34*grit),0,.86)
    bare=np.clip((core*(.55+.47*chip+.18*grit)-.58)*2.45,0,.88)
    colour=colour*(1-primer[:,None])+np.array([84,94,101])*primer[:,None]
    colour=colour*(1-bare[:,None])+np.array([119,130,135])*bare[:,None]
    rough=rough*(1-bare)+82*bare
    metal=metal*(1-bare)+209*bare
    bc,orm=bc0.copy(),orm0.copy()
    bc[indices]=np.clip(np.rint(colour),0,255).astype(np.uint8)
    orm[indices[0],indices[1],1]=np.clip(np.rint(rough),0,255).astype(np.uint8)
    orm[indices[0],indices[1],2]=np.clip(np.rint(metal),0,255).astype(np.uint8)
    # Preserve the existing metal outside the positions receiving new coating/wear.
    oldbare=(masks[:,2]>120)&(polish<.08)
    bc[indices[0][oldbare],indices[1][oldbare]]=bc0[indices[0][oldbare],indices[1][oldbare]]
    orm[indices[0][oldbare],indices[1][oldbare]]=orm0[indices[0][oldbare],indices[1][oldbare]]
    assert np.array_equal(orm[:,:,0],orm0[:,:,0]) and np.array_equal(bc[~mask],bc0[~mask])
    assert np.array_equal(orm[occupied&~face],orm0[occupied&~face])
    assert not np.any((orm[:,:,2]!=orm0[:,:,2])&~mask)
    tex=OUT/"textures"
    tex.mkdir(parents=True,exist_ok=True)
    for key,data in (("BC",bc),("ORM",orm)):
        Image.fromarray(data).save(tex/("T_C03_ForeDoorPaint_"+key+".png"))
    real=face[indices]
    def bounds_for(area):
        w=(area>.32)&real
        assert w.any()
        return dict(texels=int(w.sum()),xzCm=[round(float(t),2) for t in (x[w].min(),x[w].max(),z[w].min(),z[w].max())])
    stats=dict(generatedSourceSHA256=sha(SOURCE),meshSHA256=sha(FBX),outerTexels=int(face.sum()),
               protectedDoorTexels=int((occupied&~face).sum()),emptyGutterTexels=int((mask&~face).sum()),
               sourceRGBMedian=source_mid.tolist(),stockRGBMedian=np.median(bc0[face],axis=0).tolist(),
               brushRGBMedian=np.median(bc[face],axis=0).tolist(),originalAO=True,originalNormal=True,
               lowerSeatA=bounds_for(first),lowerSeatB=bounds_for(second),lowerFold=bounds_for(fold),
               wearLocation="Two inferred contact seats on the lower closing edge of the top-hinged leaf; no separate exterior latch node.",
               textures={p.name:sha(p) for p in sorted(tex.glob("*.png"))})
    (OUT/"paint.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
    print(json.dumps(stats,ensure_ascii=False),flush=True)


if __name__=="__main__":build()

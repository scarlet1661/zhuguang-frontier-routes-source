"""Use the exported FBX to show the fold across the crown in independent, object-only grey views."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx as fbx
case=root/'Automation/Evidence/K01LadderRim933'
row=json.loads((case/'model/manifest.json').read_bytes())['parts']['SM_K01_FlushSkin']
raw=fbx.batch_models(case/'model'/row['fbx'])['SM_K01_FlushSkin']
indices=fbx.triangles(raw)
verts=(raw['V']*[100,-100,100])[raw['corners'][indices]]
normals=(raw['N']*[1,-1,1])[indices]
slots=np.repeat(raw['mat'],raw['sizes']-2)
shades=np.array([85,180,67,108,157,138])[slots]
def unit(a):return a/np.linalg.norm(a)
def picture(eye,height,center):
    eye=unit(np.array(eye))
    right=unit(np.cross(eye,[0,0,1]));up=unit(np.cross(right,eye))
    relative=verts-center
    xy=np.stack([relative@right,-(relative@up)],axis=-1)*(1320/height)+[405,660]
    depth=relative@eye
    normal=normals.mean(axis=1)
    diffuse=np.clip(normal@unit(np.array([.21,-.57,.79])),0,1)
    spec=np.clip(normal@unit(unit(np.array([.21,-.57,.79]))+eye),0,1)**20
    values=np.clip(shades*(.73+.27*diffuse)+19*spec,0,255).astype(int)
    buf=np.full((1320,810),-np.inf)
    pix=np.full((1320,810),48,dtype=np.uint8)
    for i,(a,b,c) in enumerate(xy):
        x0,y0=np.maximum(np.floor(xy[i].min(0)).astype(int),0)
        x1,y1=np.minimum(np.ceil(xy[i].max(0)).astype(int),[809,1319])
        if x0>x1 or y0>y1:continue
        bx,by=b-a;cx,cy=c-a;det=bx*cy-by*cx
        if abs(det)<1.e-9:continue
        y,x=np.ogrid[y0:y1+1,x0:x1+1]
        u=((x+.5-a[0])*cy-(y+.5-a[1])*cx)/det
        v=(bx*(y+.5-a[1])-by*(x+.5-a[0]))/det
        interpolated=depth[i,0]+u*(depth[i,1]-depth[i,0])+v*(depth[i,2]-depth[i,0])
        zbuf=buf[y0:y1+1,x0:x1+1]
        ok=(u>=0)&(v>=0)&(u+v<=1)&(interpolated>zbuf)
        zbuf[ok]=interpolated[ok]
        pix[y0:y1+1,x0:x1+1][ok]=values[i]
    return Image.fromarray(pix).resize((270,440),Image.Resampling.LANCZOS)
panel=Image.new('RGB',(810,477),'#182024');d=ImageDraw.Draw(panel)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for i,(name,eye,h,c) in enumerate([('舷侧方向 · 单件',[.67,-.73,-.09],239,[365,-352,196]),('从上方看门楣折返',[.26,-.79,.64],238,[365,-348,198]),('左上转角 · 放大',[.58,-.75,.53],78,[387,-348,293])]):
    panel.paste(picture(eye,h,c),(i*270,37));d.text((i*270+8,7),name,font=font,fill='#eff0ed')
dest=case/'review';dest.mkdir(exist_ok=True);panel.save(dest/'grey-views.jpg',quality=94)


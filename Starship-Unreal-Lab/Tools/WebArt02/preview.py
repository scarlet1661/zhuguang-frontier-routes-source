"""Small CPU material viewer. Approximate lighting, NOT an Unreal renderer.
Only reads supplied mesh JSON and PNGs. Requires numpy and Pillow.
"""
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image, ImageDraw

def unit(a): return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def linear(a): return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(a): return np.where(a<=.0031308,a*12.92,1.055*np.maximum(a,0)**(1/2.4)-.055)
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))

def materials(inp, tex):
    base=read(inp/'models/baseline-materials.json')
    for t in read(inp/'task.json')['textures']:
        paths={c:tex/Path(f).name for c,f in t['files'].items()}
        if all(p.exists() for p in paths.values()):
            base[t['slot']]['maps']={c:np.asarray(Image.open(p).convert('RGB'),dtype=float)/255 for c,p in paths.items()}
        elif any(p.exists() for p in paths.values()):
            raise ValueError('Partial texture set: '+t['id'])
    return base

def sample(tex, uv):
    h,w=tex.shape[:2]
    x=(uv[:,0]%1)*w-.5; y=((1-uv[:,1])%1)*h-.5
    x0=np.floor(x).astype(int); y0=np.floor(y).astype(int)
    a=(x-x0)[:,None]; b=(y-y0)[:,None]
    return (tex[y0%h,x0%w]*(1-a)+tex[y0%h,(x0+1)%w]*a)*(1-b)+(tex[(y0+1)%h,x0%w]*(1-a)+tex[(y0+1)%h,(x0+1)%w]*a)*b

def render(faces, mats, eye, target, span, width=560, height=430):
    eye=np.array(eye,float); target=np.array(target,float)
    forward=unit(target-eye); right=unit(np.cross(forward,[0,0,1])); up=unit(np.cross(right,forward))
    im=np.full((height,width,3),.035); depth=np.full((height,width),np.inf)
    light=unit(np.array([1,-.6,1.8])); fill=unit(np.array([-.6,1,.7]))
    view=-forward; half=unit(light+view)
    for face in faces:
        p=np.array(face['p']); n=np.array(face['n']); uv=np.array(face['uv'])
        if np.dot(n.mean(0),view)<=0: continue
        delta=p-target; q=np.column_stack([delta@right*width/span+width/2, -delta@up*width/span+height/2])
        z=(p-eye)@forward
        x0=max(0,int(np.floor(q[:,0].min()))); x1=min(width,int(np.ceil(q[:,0].max()))+1)
        y0=max(0,int(np.floor(q[:,1].min()))); y1=min(height,int(np.ceil(q[:,1].max()))+1)
        if x1<=x0 or y1<=y0: continue
        a,b,c=q; den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-9: continue
        yy,xx=np.mgrid[y0:y1,x0:x1]; xx=xx.ravel()+.5; yy=yy.ravel()+.5
        w0=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        w1=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den; w2=1-w0-w1
        weights=np.column_stack([w0,w1,w2]); zz=weights@z
        ix=xx.astype(int); iy=yy.astype(int); good=(weights.min(1)>=-1e-6)&(zz<depth[iy,ix])
        if not good.any(): continue
        weights=weights[good]; ix=ix[good]; iy=iy[good]; zz=zz[good]
        normal=unit(weights@n); uvs=weights@uv; mat=mats[face['material']]
        colour=np.tile(mat['linearBaseColor'],(len(ix),1)); rough=np.full((len(ix),1),mat['roughness']); metal=np.full((len(ix),1),mat['metallic']); ao=np.ones((len(ix),1))
        if 'maps' in mat:
            maps=mat['maps']; colour=linear(sample(maps['BC'],uvs)); orm=sample(maps['ORM'],uvs)
            ao=orm[:,0:1]; rough=np.clip(orm[:,1:2],.08,1); metal=orm[:,2:3]
            e1,e2=p[1]-p[0],p[2]-p[0]; d1,d2=uv[1]-uv[0],uv[2]-uv[0]; det=d1[0]*d2[1]-d1[1]*d2[0]
            if abs(det)>1e-10:
                tangent=unit((e1*d2[1]-e2*d1[1])/det)
                bitangent=unit((e2*d1[0]-e1*d2[0])/det)
                nm=sample(maps['N'],uvs)*2-1
                # UV V points up; DirectX maps use the opposite green sign to this viewer's TBN.
                normal=unit(nm[:,0:1]*tangent-nm[:,1:2]*bitangent+nm[:,2:3]*normal)
        nl=np.clip(normal@light,0,1)[:,None]; nv=np.clip(normal@view,.01,1)[:,None]
        nh=np.clip(normal@half,0,1)[:,None]; vh=max(float(np.dot(view,half)),0)
        alpha=rough**2; a2=alpha**2
        distribution=a2/(np.pi*((nh**2)*(a2-1)+1)**2+1e-8)
        k=(rough+1)**2/8
        geometry=(nv/(nv*(1-k)+k))*(nl/(nl*(1-k)+k))
        f0=.04*(1-metal)+colour*metal; fresnel=f0+(1-f0)*(1-vh)**5
        specular=distribution*geometry*fresnel/(4*nv*np.maximum(nl,.001))
        diffuse=colour*(1-metal)*(1-fresnel)/np.pi
        fill_n=np.clip(normal@fill,0,1)[:,None]
        radiance=(diffuse+specular)*nl*2.8+colour*(.18+.18*fill_n)*ao+f0*.035
        im[iy,ix]=radiance; depth[iy,ix]=zz
    return Image.fromarray(np.uint8(np.clip(srgb(im),0,1)*255))

def translated(faces, offset):
    return [dict(f,p=(np.array(f['p'])+offset).tolist()) for f in faces]

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--textures',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    mats=materials(a.input,a.textures)
    kit=read(a.input/'models/repair_kit.json')['triangles']; drawer=read(a.input/'models/drawer_insert.json')['triangles']
    kit_im=render(kit,mats,[95,68,68],[1,0,7],63)
    assembly=drawer+translated(kit,[.2,0,73.4])+translated(kit,[.2,0,95.4])
    draw_im=render(assembly,mats,[126,68,140],[0,0,94],78)
    board=Image.new('RGB',(1160,640),(23,28,32)); d=ImageDraw.Draw(board)
    d.text((20,12),'CPU MATERIAL VIEW / fixed camera, light and exposure / NOT GAMEPLAY',fill='white')
    board.paste(kit_im,(20,42));board.paste(draw_im,(590,42))
    d.text((20,482),'Kit: original 280 triangles + UV0',fill='white')
    d.text((590,482),'Installed inset geometry: no freestanding base',fill='white')
    board.paste(kit_im.resize((160,123),Image.Resampling.LANCZOS),(20,510))
    board.paste(draw_im.resize((160,123),Image.Resampling.LANCZOS),(590,510))
    d.text((195,535),'160px scale check\nCompare baseline / candidate\nNo auto beauty score',fill=(180,188,194))
    d.text((765,535),'Small-view scale reference\nActual runtime light differs\nNo Unreal / GPU claim',fill=(180,188,194))
    a.output.parent.mkdir(parents=True,exist_ok=True);board.save(a.output)
    print(a.output)

if __name__=='__main__':main()

"""Small-scale finishes for the station, common to the editing stand and the client.
Coating thickness is simulated. The step, threshold and ribs remain geometry.
All samples wrap in both directions. Linear RGB masks are reflectance, roughness and metallic.
"""
import math
import numpy as np
from pathlib import Path
from PIL import Image
# repeat count per 1.30 metre UV0, then a linear tint, roughness and metal scale
LINES={
 'Transit':(1.,(.215,.318,.335),.847,.122),
 'Canvas':(4.,(.465,.396,.284),.969,.018),
 'Saddle':(4.,(.182,.255,.263),.882,.032),
 'Vitreous':(1.,(.471,.459,.421),.704,.118),
 'Rim':(1.,(.321,.347,.353),.652,.754),
}
def production(n=512):
    import dock_finish,tempfile
    rng=np.random.default_rng(117001)
    yy,xx=np.mgrid[:n,:n].astype('f')/n
    def noise(x,y=None):
        a=np.pad(rng.standard_normal((y or x,x),dtype=np.float32),3,mode='wrap')
        return np.array(Image.fromarray(a).resize((n,n),Image.Resampling.BICUBIC,box=(3,3,x+3,(y or x)+3)))
    def mask(r,g,b):
        a=np.stack(np.broadcast_arrays(r,g,b),axis=-1)
        return np.uint8(np.round(a.clip(0,1)*255.))
    def normal(h):
        x=np.roll(h,1,1)-np.roll(h,-1,1)
        y=np.roll(h,-1,0)-np.roll(h,1,0)
        m=.5/np.sqrt(1+x*x+y*y)
        return mask(.5+x*m,.5+y*m,.5+m)
    # Diagonal two-over-two warp on the wool covers. Thread length and
    # fibrillation are anisotropic; do not bake a camera highlight.
    u,v=xx*108,yy*132
    toss=noise(71)*.058
    wu=np.cos(math.tau*(u+toss))
    wv=np.cos(math.tau*(v+toss*.6))
    twill=np.sin(math.tau*(u-v)/4.)
    fuzz=noise(n); weft=.5*(wu+wv)+.5*(wu-wv)*np.tanh(6*twill)
    body=.021*noise(5)+.057*noise(47)+.049*noise(6,134)+.045*noise(129,5)+.087*fuzz
    canvas=mask(.748+body+.174*weft+.081*twill,.884-body*.36+.093*weft,.079)
    canvas_n=normal(.182*weft+.103*twill+.042*fuzz+.128*body)
    # Nitrile aisle runner with shallow countersunk dots and abrasive grains.
    x=((xx*52+np.floor(yy*52)*.5)%1)-.5
    y=((yy*52)%1)-.5
    p=np.sqrt(x*x+y*y)
    d=np.clip((.407-p)*10.,0.,1.)
    aggregate=noise(187); fines=noise(n)
    dash=noise(53,312)*.067+noise(15)*.031
    runner=mask(.824-.174*d+.047*fines+dash+.044*aggregate,.793+.079*d+.083*fines+.062*aggregate,.29)
    runner_n=normal(-.129*d+.053*fines+.047*aggregate+.13*dash)
    with tempfile.TemporaryDirectory(prefix='zg-swatch-')as area:
        dock_finish.printwork(Path(area),1024)
        def read(name):
            with Image.open(Path(area)/name)as im:return np.array(im.resize((n,n),Image.Resampling.LANCZOS))
        a=read('T_Rolled.png').astype('f')/255.-.5; coat=read('T_Peel.png').astype('f')/255.-.5
    # A powder-coated bulkhead needs a very different surface from a
    # brushed reveal. Reserve streaks for the specular response of the extrusion.
    fines=noise(n)
    rolled=mask(.891+.055*a[:,:,0]+.008*noise(9)+.014*fines,.813+.215*a[:,:,1]+.115*a[:,:,2]+.018*fines,.88+.071*a[:,:,1])
    passmark=noise(23,382)
    oxide=mask(.829+.082*a[:,:,0]+.013*passmark+.011*fines,.754+.171*a[:,:,1]+.056*passmark,.884+.09*a[:,:,2])
    milled=normal(.018*passmark+.014*fines+.022*noise(81))
    cn=mask(.5+coat[:,:,0]*.393,.5+coat[:,:,1]*.393,.993)
    return dict(Canvas=(canvas,canvas_n),Transit=(runner,runner_n),Vitreous=(rolled,cn),Rim=(oxide,milled))
def index(line):
    return 'Canvas' if line=='Saddle' else line
def printwork(root):
    for key,(surface,normal) in production().items():
        for what,data in (('Mask',surface),('Relief',normal)):
            Image.fromarray(data).save(root/('T_Way'+key+what+'.png'))
def web(scene):
    import io
    maps=production()
    g=scene.g
    g.setdefault('textures',[]);g.setdefault('images',[])
    def png(name,a):
        out=io.BytesIO()
        Image.fromarray(a).save(out,format='PNG',compress_level=3)
        data=out.getvalue()
        at=len(scene.buf)
        scene.buf.extend(data)
        scene.buf.extend(bytes((-len(data))%4))
        view=scene.add('bufferViews',dict(buffer=0,byteOffset=at,byteLength=len(data)))
        asset=scene.add('images',dict(bufferView=view,mimeType='image/png',name=name))
        return scene.add('textures',dict(source=asset))
    slots={}
    if 'KHR_texture_transform' not in g['extensionsUsed']:g['extensionsUsed'].append('KHR_texture_transform')
    for key,(surface,normal) in maps.items():
        r=surface[:,:,0].astype('f')/255.
        rgb=np.uint8(np.round(np.where(r>.0031308,1.055*r**(1./2.4)-.055,12.92*r).clip(0.,1.)*255.))
        # UE import uses the opposite bitangent relative to GLB.
        n=normal.copy();n[:,:,1]=255-n[:,:,1]
        slots[key]=(png(key+'Base',np.repeat(rgb[...,None],3,axis=-1)),png(key+'Finish',surface),png(key+'Normal',n))
    def apply(k,line,neutral=False):
        m=g['materials'][k]
        p=m['pbrMetallicRoughness']
        repeat,tint,rough,metal=LINES[line]
        if not neutral:
            p.update(baseColorFactor=[*tint,1.],roughnessFactor=rough,metallicFactor=metal)
        def uv(id):
            n={'index':id}
            if repeat!=1:n['extensions']={'KHR_texture_transform':{'scale':[repeat,repeat]}}
            return n
        slots0=slots[index(line)]
        p.update(baseColorTexture=uv(slots0[0]),metallicRoughnessTexture=uv(slots0[1]))
        m['normalTexture']=uv(slots0[2])
    return apply

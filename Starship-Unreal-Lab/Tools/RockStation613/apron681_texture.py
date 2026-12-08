"""Unique surface art for the 140 x 120 m belt-mine pad. Coordinates are station metres."""
from pathlib import Path
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[2]/'Automation/Evidence/Apron681/art'

def band(d,half,feather):
    t=np.clip((half+feather-abs(d))/(2*feather),0,1)
    return t*t*(3-2*t)

def periodic(x,pitch):
    return (x+pitch*.5)%pitch-pitch*.5

def tint(surface,weight,colour):
    return surface+(np.asarray(colour)-surface)*weight[...,None]

def build():
    root.mkdir(parents=True,exist_ok=True)
    n=2048
    # TextureCoordinate UV0 is measured on the engine cube. Do the computations
    # in metres so diagonal corners and normal gradients have true aspect ratio.
    samples=(np.arange(n,dtype=np.float32)+.5)/n-.5
    x,y=np.meshgrid(samples*140,samples*120)
    row=np.floor(y/7)
    xseam=periodic(x+row%2*8.75,17.5)
    yseam=periodic(y,7)
    joint=np.minimum(abs(xseam),abs(yseam))
    body=1-band(joint,0.09,0.065)
    index=np.floor((x+row%2*8.75)/17.5+.5)
    roller=np.sin((x*.77+y*.14))*0.8+np.sin(x*.29-y*.18)*.7
    plate=np.sin(index*7.83+row*2.43)*3.2
    bc=np.zeros((n,n,3),dtype=np.float32)+[112,115,117]+(roller+plate)[...,None]
    bc=tint(bc,1-body,[57,63,66])
    # Outer maintenance aprons have shorter removable covers; keep the central
    # landing bed quiet. Broad bands are load frames containing flush tie-downs.
    offset=abs(y)-35.
    apron=np.clip((offset-1.4)/.18,0,1)
    cover=band(periodic(x,7),.085,.055)
    outer=np.zeros_like(bc)+[102,105,105]+(1.8*np.sin(np.floor(x/7+.5)*2.81)+roller)[...,None]
    outer=tint(outer,cover*.66,[49,55,57])
    outer=tint(outer,band(yseam,.09,.05),[66,70,70])
    bc=bc*(1-apron[...,None])+outer*apron[...,None]
    frame=band(offset,1.4,.1)
    side_edge=band(abs(offset)-1.34,.09,.055)
    head_joint=band(periodic(x,14),.12,.06)
    frame_colour=np.zeros_like(bc)+[93,96,95]+roller[...,None]
    frame_colour=tint(frame_colour,head_joint,[57,62,63])
    bc=bc*(1-frame[...,None])+frame_colour*frame[...,None]
    bc=tint(bc,side_edge,[60,65,65])
    # Two clipped-end recesses per carrier, each 1.6 x .66 m with a metal crossbar.
    dx=periodic(x-3.5,7)
    distance=np.maximum(abs(offset)-.33,abs(dx)+.68*abs(offset)-.8)
    socket=np.clip((.055-distance)/.11,0,1)
    flange=np.clip((.23-distance)/.11,0,1)
    latch=socket*band(dx,.10,.045)
    bc=tint(bc,flange,[129,131,126])
    bc=tint(bc,socket,[35,41,43])
    bc=tint(bc,latch,[141,140,131])
    # The PBR map carries the distinction between coated landing sheets and
    # exposed metal castings. No emission or lighting painted into base colour.
    rough=178+3*roller+plate
    metal=np.full_like(x,20)
    rough=rough*(1-frame)+151*frame
    metal=metal*(1-frame)+64*frame
    rough=rough*(1-flange)+115*flange+65*socket-50*latch
    metal=metal*(1-flange)+201*flange-155*socket+148*latch
    ao=255-35*(1-body)*(1-frame)*(1-apron)-70*socket+45*latch
    height=-.015*((1-body)*(1-apron)*(1-frame)+cover*apron)-.018*side_edge-.055*socket+.044*latch
    gy,gx=np.gradient(height,120/n,140/n)
    # Unreal DirectX tangent normal: +G points along increasing V.
    normal=np.stack((-gx,-gy,np.ones_like(x)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    for suffix,pixels in [('BC',bc),('ORM',np.stack((ao,rough,metal),-1)),('N',(normal+1)*127.5)]:
        Image.fromarray(np.uint8(np.clip(np.rint(pixels),0,255))).save(root/f'T_W11_Apron_{suffix}.png')

if __name__=='__main__':
    build()

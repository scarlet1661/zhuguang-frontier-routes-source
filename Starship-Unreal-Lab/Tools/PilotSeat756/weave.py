"""A repeatable 8 cm seat-fabric swatch, with fine twill and a matching normal."""
from pathlib import Path
import numpy as np
from PIL import Image
out=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01PilotSeatStudy/open-frame-b/textures"
out.mkdir(parents=True,exist_ok=True)
n=256
y,x=np.mgrid[:n,:n]
fx=x/8
fy=y/8
warp=np.cos(fx*2*np.pi)
weft=np.cos(fy*2*np.pi)
over=((np.floor(fx+.5).astype(int)-np.floor(fy+.5).astype(int))%4)<2
height=np.where(over,.61*warp+.18*weft,.61*weft+.18*warp)
yarn=np.sin(2*np.pi*(x*63+y*15)/n)*np.cos(2*np.pi*(x*7-y*51)/n)
wide=np.cos(2*np.pi*(3*x+y)/n)*np.cos(2*np.pi*(x-5*y)/n)
base=np.array([52,62,65])
color=base+((height*10.8+yarn*2.4+wide*1.8)[...,None])*np.array([.91,1.,1.04])
Image.fromarray(np.uint8(np.clip(color,0,255))).save(out/"T_K01_SeatWeave_BC.png")
dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*.23
dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*.23
normal=np.stack((-dx,dy,np.ones_like(dx)),axis=-1)
normal/=np.linalg.norm(normal,axis=-1)[...,None]
Image.fromarray(np.uint8(np.round((normal*.5+.5)*255))).save(out/"T_K01_SeatWeave_N.png")

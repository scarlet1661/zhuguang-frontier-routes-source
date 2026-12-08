"""Bake a unique UV0 cloth panel. Colour carries yarn dye, never the drape's shadow."""
from pathlib import Path

import numpy as np
from PIL import Image


OUT = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BunkCurtainStudy/strap-a/drape-r2/textures"
OUT.mkdir(parents=True,exist_ok=True)
rng = np.random.default_rng(75502)
w,h = 1024,2048
x = (np.arange(w,dtype=np.float32)[None,:]+.5)/w*68
y = (h-np.arange(h,dtype=np.float32)[:,None]-.5)/h*147


def variation(samples, knots):
    positions=np.linspace(0,samples-1,knots)
    return np.interp(np.arange(samples),positions,rng.normal(size=knots)).astype(np.float32)


# Two-over-one twill. Tiny changes in thread spacing leave a faint visible
# slub at grazing angles while filtered mip levels average out from the aisle.
warp=x/.174 + .10*variation(h,38)[:,None]
weft=y/.205 + .08*variation(w,33)[None,:]
wx=np.cos(2*np.pi*warp)
wy=np.cos(2*np.pi*weft)
pick=(np.floor(warp+.5)+np.floor(weft+.5))%3
top=np.where(pick<2,(wx+1)*.5,(wy+1)*.5)
valley=(1-np.maximum(wx,wy))*.22
height=.027*top-.013*valley
dye=2.8*top+1.5*variation(w,118)[None,:]+1.3*variation(h,191)[:,None]
dye+=.85*variation(w,24)[None,:]+.7*variation(h,39)[:,None]
# Coarse doubled yarn carries the large-scale visible grain. Different lengths
# and changing tension keep it from looking like printed crosshatching.
bundle_x=x/.46+.11*variation(h,122)[:,None]
bundle_y=y/.53+.13*variation(w,72)[None,:]
along=np.cos(2*np.pi*bundle_x)*.5+.5
across=np.cos(2*np.pi*bundle_y)*.5+.5
over=(np.floor(bundle_x+.5)-np.floor(bundle_y+.5))%3!=0
slub=np.where(over,along,across)-.5
height+=.029*slub
dye+=15.5*slub+2.7*variation(w,83)[None,:]+1.45*variation(h,118)[:,None]

# The header is doubled, with one row of stitching. The turned bottom and
# selvedges have a narrower seam. Their shadows are rendered by the mesh.
for pos in (.94,1.54,131.9,132.65):
    thread=np.exp(-((y-pos)/.145)**2)*np.maximum(0,np.cos(x*(2*np.pi/.82)))**.40
    height+=.047*thread
    dye+=17.*thread
for pos in (1.0,66.9):
    thread=np.exp(-((x-pos)/.106)**2)*np.maximum(0,np.cos(y*(2*np.pi/.62)+.4))**.43
    height+=.042*thread
    dye+=7.7*thread
# Narrow box stitches secure the sewn ring ends. Only their UV island sees
# these marks; the rest of the curtain uses the lower 94 percent of the atlas.
tx=(x/68-.45)*(3.88/.054)
ty=(y/147-.947)*147
inside=(np.abs(tx)<1.67)&(ty>.4)&(ty<5.65)
lines=np.minimum.reduce(np.broadcast_arrays(np.abs(np.abs(tx)-1.48),np.abs(ty-.67),
                                            np.abs(ty-5.38),np.abs(np.abs(tx)-(np.abs(ty-3.025)*.63))))
sewn=inside*np.exp(-(lines/.105)**2)*(.28+.72*np.maximum(0,np.cos((tx+ty)*2*np.pi/.66))**.38)
dye+=19.*sewn
height+=.044*sewn
rgb=np.round(np.clip(np.array([153.,146.,132.],dtype=np.float32)+dye[:,:,None],0,255)).astype(np.uint8)
Image.fromarray(rgb).save(OUT/"T_K01_BerthCanvas_BC.png")
# UV V increases upwards. The green component is encoded in DirectX convention.
dy,dx=np.gradient(height,147/h,68/w)
n=np.stack([-dx,-dy,np.ones_like(dx)],axis=-1)
n/=np.sqrt((n*n).sum(-1,keepdims=True))
Image.fromarray(np.round((n*.5+.5)*255).astype(np.uint8)).save(OUT/"T_K01_BerthCanvas_N.png")

"""Seamless heathered upholstery swatch and isolated Unreal textile import."""
import os
from pathlib import Path
import sys

LAB=Path(os.environ.get('WF_DECK_LAB',Path(__file__).resolve().parents[2]))
OUT=LAB/'Automation/Evidence/K01BeddingStudy/bedside-wall-b'
FOLDER='/Game/Wayfarer/BunkWall783'
MAT='M_K01_WovenBolster'
TEX='T_K01_WovenBolster_'

def swatch():
    import numpy as np
    from PIL import Image
    size=1024
    v,u=(np.indices((size,size),dtype=float)+.5)/size
    tau=2*np.pi
    # A 32 cm upholstery repeat. Each yarn crosses two picks before passing under.
    wx=160*u+.11*np.sin(tau*(3*v+2*u))+.045*np.sin(tau*(8*v-3*u))
    wy=144*v+.09*np.cos(tau*(3*u-2*v))+.035*np.sin(tau*(9*u+4*v))
    ix=np.floor(wx).astype(int); iy=np.floor(wy).astype(int)
    a=.5-.5*np.cos(tau*wx); b=.5-.5*np.cos(tau*wy)
    top=(ix-iy)%4<2
    blend=np.where(top,.74+.16*a,.26-.16*b)
    yarn=blend*a+(1-blend)*b
    rng=np.random.default_rng(783)
    dyes=blend*rng.normal(0,1,160)[ix%160]+(1-blend)*rng.normal(0,1,144)[iy%144]
    freq=np.fft.fftfreq(size)
    fibres=np.fft.ifft2(np.fft.fft2(rng.normal(size=(size,size)))*np.exp(-(freq[:,None]**2+freq[None,:]**2)/.0042)).real
    fibres/=fibres.std()
    color=np.array([104.,106.,91.])+((yarn-.5)*10.5+3.3*dyes+1.5*fibres)[:,:,None]
    relief=.9*yarn+.12*dyes+.045*fibres
    dx=.21*(np.roll(relief,-1,1)-np.roll(relief,1,1))
    dy=.21*(np.roll(relief,-1,0)-np.roll(relief,1,0))
    n=np.stack((-dx,dy,np.ones_like(dx)),axis=2)
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    textures=OUT/'textures';textures.mkdir(parents=True,exist_ok=True)
    # Power-of-two dimensions preserve the mip chain and wrapping on the cooked client.
    def save(a,suffix):
        image=Image.fromarray(np.uint8(np.rint(np.clip(a,0,255))))
        image.save(textures/(TEX+suffix+'.png'))
    save(color,'BC');save((n*.5+.5)*255,'N')

if 'WF_DECK_PHASE' in os.environ:
    sys.path.insert(0,str(LAB/'Tools/K01Bedding'))
    # The existing pillow tool also runs as an editor entry point on import.
    # Select this sample before invoking the shared material import once.
    phase=os.environ.pop('WF_DECK_PHASE')
    try:
        import pillow_b_cotton as textile
    finally:
        os.environ['WF_DECK_PHASE']=phase
    textile.OUT,textile.FOLDER,textile.MATERIAL,textile.TEXTURE=OUT,FOLDER,MAT,TEX
    textile.native()
elif __name__=='__main__':
    swatch()

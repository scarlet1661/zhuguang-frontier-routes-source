"""Generate the dedicated 32 cm reverse-twill cloth sample for the B2 dining seat."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


STUDY = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy"
OUTPUT = STUDY / "galley-dining-b/seat-b-fine/textures"
OLD_COLOR = STUDY / "berth-header-fabric-continuous/textures/T_K01_BerthFasciaWeave_BC.png"
SIZE, TILE_MM = 2048, 320.
ENDS, PICKS = 384, 352
HALF_CHEVRON = 16


def sample_periodic(grid, x, y):
    """Smoothly interpolate a periodic dye or thread-spacing field."""
    h, w = grid.shape
    col, row = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    tx, ty = x-col, y-row
    tx, ty = tx*tx*(3.-2.*tx), ty*ty*(3.-2.*ty)
    lo = grid[row%h,col%w]*(1-tx) + grid[row%h,(col+1)%w]*tx
    hi = grid[(row+1)%h,col%w]*(1-tx) + grid[(row+1)%h,(col+1)%w]*tx
    return lo+(hi-lo)*ty


def textures():
    rng=np.random.default_rng(81246)
    def variation(h,w):
        return rng.normal(size=(h,w)).astype(np.float32)
    warp_path, weft_path = variation(9,16), variation(14,11)
    warp_dye, weft_dye = variation(59,ENDS), variation(PICKS,57)
    warp_fibre, weft_fibre = variation(149,ENDS), variation(PICKS,131)
    tint_field = variation(6,7)
    tone = np.zeros((SIZE,SIZE),dtype=np.float32)
    chroma = np.zeros_like(tone)
    height = np.zeros_like(tone)
    for first in range(0,SIZE,128):
        band = slice(first,first+128)
        y,x=np.ogrid[first:first+128,:SIZE]
        for ox,oy in ((.25,.25),(.75,.25),(.25,.75),(.75,.75)):
            u,v=(x+ox)/SIZE,(y+oy)/SIZE
            warp=ENDS*u+.088*sample_periodic(warp_path,16*u,9*v)
            weft=PICKS*v+.089*sample_periodic(weft_path,11*u,14*v)
            i,j=np.floor(warp).astype(np.int32), np.floor(weft).astype(np.int32)
            ax,ay=warp-i-.5,weft-j-.5
            # Each float spans two crossings. At the end of 16 ends the twill
            # changes hand; the yarns themselves continue across the reversal.
            tooth=i%(2*HALF_CHEVRON)
            rising=tooth<HALF_CHEVRON
            shift=np.where(rising,tooth,2*HALF_CHEVRON-1-tooth)
            sign=np.where(rising,1.,-1.)
            warp_top=.5+.5*np.sin((weft-shift)*np.pi/2)
            weft_top=.5-.5*np.sin((j+.5-shift-sign*ax)*np.pi/2)
            dw=sample_periodic(warp_dye,i,59*v)
            df=sample_periodic(weft_dye,57*u,j)
            fw=sample_periodic(warp_fibre,i,149*v)
            ff=sample_periodic(weft_fibre,131*u,j)
            # Round, compact yarns. The relief is physically scaled in mm,
            # with a soft intersection between adjacent over/under threads.
            crown_w=np.clip(1.-(ax/(.55+.015*np.tanh(fw)))**2,0,1)**.72
            crown_f=np.clip(1.-(ay/(.55+.015*np.tanh(ff)))**2,0,1)**.72
            hw=(.033+.100*warp_top)*crown_w
            hf=(.033+.100*weft_top)*crown_f
            exposed=.5+.5*np.tanh((hw-hf)/.010)
            yarn_dye=exposed*dw+(1-exposed)*df
            fibre=exposed*fw+(1-exposed)*ff
            warp_ply=np.sin(2*np.pi*(1.25*warp+.375*weft))
            weft_ply=np.sin(2*np.pi*(1.25*weft-.375*warp))
            ply=exposed*warp_ply+(1-exposed)*weft_ply
            lift=.5*(hw+hf+np.sqrt((hw-hf)**2+.012**2))
            height[band]+=(lift+.0029*ply+.0018*np.tanh(fibre))*.25
            # Only fibre dye is encoded in BC. Lighting, edge highlights, seams
            # and shadowing are supplied by the native material and seat shape.
            dye=8.4*(exposed-.5)+3.25*np.tanh(yarn_dye)+1.5*np.tanh(fibre)
            dye+=.88*ply+.43*sample_periodic(tint_field,7*u,6*v)
            tone[band]+=dye*.25
            chroma[band]+=(.45*np.tanh(yarn_dye)+.28*(exposed-.5))*.25

    old=np.asarray(Image.open(OLD_COLOR).convert("RGB"),dtype=np.float32)
    rgb=np.stack((tone+chroma,tone,tone-.85*chroma),axis=2)
    rgb+=old.mean(axis=(0,1),dtype=np.float64)-rgb.mean(axis=(0,1),dtype=np.float64)
    color=np.rint(rgb).clip(0,255).astype(np.uint8)
    # Positive V runs down the stored image. This is the established DirectX
    # convention for this ship's imported normals, with green left unflipped.
    scale=SIZE/(2*TILE_MM)
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*scale
    dy=(np.roll(height,-1,0)-np.roll(height,1,0))*scale
    normals=np.stack((-dx,dy,np.ones_like(dx)),axis=2)
    normals/=np.linalg.norm(normals,axis=2,keepdims=True)
    normal_bytes=np.rint((.5*normals+.5)*255).clip(0,255).astype(np.uint8)
    return color,normal_bytes,old,height


def color_stats(rgb):
    luma=rgb@np.array([.2126,.7152,.0722],dtype=np.float32)
    # Physical frequencies at matched texel density: patches are 5 mm across.
    block=luma.shape[0]//64
    patches=luma.reshape(64,block,64,block).mean(axis=(1,3))
    def edge_ratio(a):
        return round(float(np.abs(a[:,-1]-a[:,0]).mean()/np.abs(np.diff(a,axis=1)).mean()),3)
    return dict(meanSRGB255=rgb.mean(axis=(0,1),dtype=np.float64).round(3).tolist(),
                lumaSD=round(float(luma.std()),3),fiveMmPatchLumaSD=round(float(patches.std()),3),
                borderToInternalStepXY=[edge_ratio(luma),edge_ratio(luma.T)])


def main():
    assert ENDS%(2*HALF_CHEVRON)==0 and PICKS%4==ENDS%4==0
    color,normals,old,height=textures()
    OUTPUT.mkdir(exist_ok=True,parents=True)
    digest={}
    for suffix,pixels in (("BC",color),("N",normals)):
        path=OUTPUT/("T_K01_SeatFine_"+suffix+".png")
        Image.fromarray(pixels).save(path)
        digest[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    old_stats,stats=color_stats(old),color_stats(color)
    assert max(abs(np.array(stats["meanSRGB255"])-old_stats["meanSRGB255"]))<.05
    assert stats["fiveMmPatchLumaSD"]<old_stats["fiveMmPatchLumaSD"]
    receipt=dict(resolution=SIZE,tileMm=TILE_MM,warpEnds=ENDS,weftPicks=PICKS,
                 pitchMm=[round(TILE_MM/ENDS,4),round(TILE_MM/PICKS,4)],
                 weave="2 over / 2 under reverse twill; 16 warp ends per half-chevron",
                 priorColor=old_stats,candidateColor=stats,
                 normalEncoding="DirectX, RGB8, no green flip, import BC5 / linear",
                 heightP05MedianP95Mm=np.percentile(height,[5,50,95]).round(4).tolist(),
                 shaderRoughness=.88,sha256=digest)
    (OUTPUT/"weave-source.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt),flush=True)


if __name__=="__main__":
    main()

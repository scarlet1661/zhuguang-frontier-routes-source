"""The cut cloth panel. All distances for the checks, hem and sewing are in centimetres."""
from math import cos, exp, pi, sin

MARGIN=.014


def cut_row(t,fall):
    ease=t*t*(3.-2.*t)
    fold=166.8+11.4*t+4.8*exp(-((t-.71)/.26)**2)+1.3*sin(pi*t)+2.4*fall
    width=9.5+19.*ease+7.7*exp(-((t-.73)/.22)**2)-7.*fall+1.3*sin(5.9*t)
    radius=1.23+1.06*ease+.79*exp(-((t-.72)/.17)**2)-.4*fall
    end=323.6-.68*cos(3.5*t)-.34*fall
    return fold,width,radius,end


def panel_uv(run,limits,t,fall):
    u=(run-limits[0])/(limits[-1]-limits[0])
    v=(108.*t+18.*fall)/126.
    return (MARGIN+(1.-2.*MARGIN)*u,1.-MARGIN-(1.-2.*MARGIN)*v)


def maps(folder,name):
    from pathlib import Path
    import numpy as np
    from PIL import Image

    w=h=2048
    norm=1.-2.*MARGIN
    u=((np.arange(w,dtype=np.float32)+.5)/w-MARGIN)/norm
    tau=2.*np.pi
    rng=np.random.default_rng(778)
    warp_tint=rng.normal(0,1,4096)
    weft_tint=rng.normal(0,1,4096)
    base=np.array([150.,148.,132.])
    green=np.array([48.,72.,70.])
    bc=np.empty((h,w,3),np.uint8)
    nm=np.empty_like(bc)
    for row in range(0,h,96):
        last=min(h,row+96)
        # Include neighbouring texels when differentiating the hem and weave.
        rows=np.arange(row-1,last+1)
        v=(((rows+.5)/h-MARGIN)/norm)[:,None]
        across=126.*v
        t=np.clip(across/108.,0.,1.)
        fall=np.clip((across-108.)/18.,0.,1.)
        fold,width,radius,end=np.array([cut_row(y,z) for y,z in zip(t[:,0],fall[:,0])]).T
        start=(fold-width-np.pi*radius)[:,None]
        span=end[:,None]-start
        tx=start+u*span
        ty=-292.+across
        # Keep yarns on the cut panel; turning the cloth carries them around the roll.
        gx=tx+.47*np.sin(.019*tx+.033*ty)+.18*np.sin(.063*ty-.041*tx)
        gy=ty+.62*np.sin(.038*tx+.014*ty)+.13*np.cos(.073*tx-.064*ty)
        wx=gx/.176+.17*np.sin(.28*gy+.135*gx)
        wy=gy/.188+.16*np.cos(.19*gx-.27*gy)
        iw=np.floor(wx).astype(int)
        iv=np.floor(wy).astype(int)
        faces=(iw-iv)%4<2
        warp=.5-.5*np.cos(tau*wx)
        weft=.5-.5*np.cos(tau*wy)
        crossing=np.where(faces,.66+.17*warp,.34-.17*weft)
        relief=crossing*warp+(1.-crossing)*weft

        def stripe(pos,shift):
            d=np.abs((pos-shift+18.)%36.-18.)
            return np.clip((.79-d)/.16,0,1)+.26*np.clip((.145-np.abs(d-1.12))/.11,0,1)

        a=stripe(gx,13.3)
        b=stripe(gy,8.3)
        dye=1.-(1.-a*(.42+.58*crossing))*(1.-b*(1.-.58*crossing))
        fibre=crossing*warp_tint[iw%4096]+(1.-crossing)*weft_tint[iv%4096]
        nap=.54*np.sin(.71*gx+.25*gy+1.7*np.sin(.16*gy))+.48*np.cos(.34*gx-.78*gy)

        # Two rows of lockstitch on a turned-under hem. The longitudinal and
        # transverse lines run around each actual cut edge, including under the flap.
        long_edge=np.minimum(u*span,(1.-u)*span)
        side_edge=np.minimum(across,126.-across)
        edge=np.minimum(long_edge,side_edge)
        along=np.where(long_edge<side_edge,gy,gx)
        inside=np.maximum(edge,0.)
        stitch=np.zeros_like(relief)
        trough=np.zeros_like(relief)
        for inset,period,phase in ((.78,.61,0.),(1.48,.60,.31)):
            track=inside-inset-.038*np.sin(2.1*along)-.021*np.sin(5.3*along)
            cycle=.5+.5*np.cos(tau*(along/period+phase))
            stitch+=np.exp(-(track/.105)**2)*np.clip((cycle-.08)/.66,0.,1.)
            trough+=np.exp(-(track/.235)**2)
        # Vary the dye between fibres, not with the lighting of a particular view.
        tone=9.8*(relief-.5)+2.65*fibre+1.35*nap+6.4*stitch
        col=base+(green-base)*dye[:,:,None]+tone[:,:,None]
        bc[row:last]=np.uint8(np.clip(np.rint(col[1:-1]),0,255))

        # The binding and compressed stitch beds supply their own surface normals.
        # Two larger, non-repeating wavelengths break up the nap at grazing angles.
        height=(.105*np.exp(-(inside/.54)**2)-.075*trough+.087*stitch+
                .023*(relief-.5)+.010*fibre+.018*nap)
        dx=np.gradient(height,axis=1)*(norm*w/span)
        dy=np.gradient(height,axis=0)*(norm*h/126.)
        vec=np.stack((-dx,dy,np.ones_like(dx)),axis=2)
        vec/=np.linalg.norm(vec,axis=2,keepdims=True)
        nm[row:last]=np.uint8(np.rint((vec[1:-1]*.5+.5)*255))
    path=Path(folder)
    path.mkdir(parents=True,exist_ok=True)
    Image.fromarray(bc).save(path/(name+"BC.png"))
    Image.fromarray(nm).save(path/(name+"N.png"))

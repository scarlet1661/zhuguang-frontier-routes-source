"""Physical-scale surface sheets for the ground port and its produce."""
from pathlib import Path
import numpy as np
from PIL import Image
import floodplain as fp
import io
def png(p):
    b=io.BytesIO()
    Image.fromarray(np.rint(fp.sat(p)*255).astype('u1')).save(b,format='PNG',compress_level=2)
    return b.getvalue()

def leaf(side=768):
    # One petiole, alternating primary branches, smaller sunward veins.
    # U follows the width of a tapered blade. The root and tip taper in
    # geometry: compensate the stroke width so the vein does not vanish.
    x=(np.arange(side,dtype='f')+.5)/side
    u,t=np.meshgrid(2*x-1,x)
    n=fp.noise;fade=fp.fade;mix=fp.mix
    wax=.67*n(u,t,.26,7)+.27*n(u,t,.10,13)+.06*n(u,t,.044,2)
    flesh=.74*n(u,t,.054,44)+.26*n(u,t,.017,14)
    pore=.58*n(u,t,.007,28)+.42*n(u,t,.003,12)
    a=abs(u)
    stem=.017+.094*(1.-t)**2
    mid=fade(1.23,.2,a/stem)*fade(.996,.76,t)
    tissue=fade(1.9,.25,a/stem)
    branch=np.zeros_like(t)
    cushion=branch.copy()
    fibril=branch.copy()
    for sign,start in ((1,[.076,.23,.401,.558,.699,.809]),
                       (-1,[.129,.287,.46,.602,.732,.831])):
        for j,v in enumerate(start):
            reach=1.03-v*.41+.037*np.cos(j*1.782)
            r=a/reach
            run=(.24-.123*v)*r+(.051-.03*v)*r**2
            y=t-(v+run+.006*r*n(a,t,.175,j*8+1))
            mask=fade(-.025,.017,u*sign)*fade(1.,.46,r)
            width=(.0098-.0065*v)*(.97-.54*r)
            vein=fade(width*1.45,.0,abs(y))*mask
            branch=np.maximum(vein,branch)
            cushion+=mask*fade(.062,.0,abs(y))
            for i in (.228,.453,.637):
                v0=(r-i)*.27
                line=abs(y-v0+.003*flesh)
                thin=fade(.0,.04,r-i)*fade(.37,.017,r-i)
                fibril=np.maximum(fibril,thin*mask*fade(.0036,.0,line))
    edge=fade(.905,1.,a)
    chlor=fp.sat(.31+.22*t+wax*.24+.066*flesh+.043*pore+.11*edge
                  +.099*fibril+.064*cushion+.09*tissue)
    mat=mix(np.array([.134,.338,.159]),np.array([.538,.831,.356]),chlor[:,:,None])
    mat=mix(mat,np.array([.855,.921,.578]),fp.sat(.7*mid+.325*branch+.054*fibril)[:,:,None])
    mat*=mix(.668,1.,fade(.02,.36,t))[:,:,None]
    thick=4.12*mid+2.3*tissue+.814*branch+1.27*cushion+.244*fibril
    thick+=.82*wax+.306*flesh+.042*pore+.135*edge
    v,w=np.gradient(thick)
    vec=np.stack([-w,v,np.ones_like(w)],-1)
    vec/=np.linalg.norm(vec,axis=2)[:,:,None]
    return {'T_Lamina':png(mat),'T_Rib':png(.5+.5*vec)}

def concrete(mine,side=2048):
    # UV is position in the real local frame. 4 x 5 m poured bays, tyre
    # traces from the carrier, low spots around the drainage off the apron.
    x=(np.arange(side,dtype='f')+.5)/side
    img=np.empty((side,side,3),'f')
    n=fp.noise;fade=fp.fade
    for k in range(0,side,128):
        X,Y=np.meshgrid(x*141.-70.5,x[k:k+128]*121.-60.5)
        a=(X+70)/5;b=(Y+60)/4
        dx=abs(fp.frac(a+.5)-.5)*5
        dy=abs(fp.frac(b+.5)-.5)*4
        seam=np.minimum(dx,dy)
        mill=fp.rnd(np.floor(a),np.floor(b))
        edge=np.minimum(70.-abs(X),60.-abs(Y))
        dust=n(X,Y,13,4)*.46+n(X,Y,4.,17)*.35+n(X,Y,.75,7)*.21
        chips=n(X,Y,.126,92)*.57+n(X,Y,.067,11)*.51
        grid=fade(.077,.022,seam+.022*chips)
        bead=fade(.083,.021,abs(seam-.114))
        age=1.+.158*mill+.142*dust+.116*chips-.641*grid+.093*bead
        mat=np.array(([.209,.176,.146] if mine else [.186,.206,.197]),'f')*age[:,:,None]
        gutter=fade(.26,.14,abs(edge-2.76))
        notch=fade(.164,.106,abs(fp.frac((X+Y)*2.2)-.5))
        mat*=(1.-gutter*(.33+.31*notch))[:,:,None]
        wheel=fade(.23,.046,abs(abs(X)-.927))*fade(4,8,Y)*fade(33,28,Y)
        wheel+=fade(.488,.25,abs(abs(Y-(42 if mine else 45))-1.72))*fade(-7,13,X)
        mat*=(1.-.235*wheel-.103*fade(16,5,np.hypot(X,Y)))[:,:,None]
        # Oxide-rich mine dust, olive soil in the valley, confined to joints
        # and low edges where traffic and run-off actually deposit them.
        amount=fp.sat(.114*dust+(.31+.26*dust)*fade(12,2,edge)+.078*chips+.18*grid)
        ground=np.array([.328,.179,.082]if mine else[.12,.118,.068])
        mat=fp.mix(mat,ground,amount[:,:,None])
        # Keep clear of the actual 23.11 x 12.84 metre K01 plus service
        # clearance. The painted arrest frame already exists on the floor.
        # Four approach-facing white bands sit beyond it, with an uninterrupted
        # path for the freight tug. No line crosses the loading gate.
        portal=fade(.83,.66,abs(abs(Y)-12.6))*fade(7.97,7.76,abs(abs(X)-24.9))
        lane=fade(.267,.171,abs(abs(Y)-18.))*fade(55.,54.7,abs(X))
        stop=fade(.413,.313,abs(abs(X)-52.))*fade(14.,13.7,abs(abs(Y)-32.))
        lane*=fade(5.1,5.4,abs(X))+(1.-fade(5.1,5.4,abs(X)))*fade(12.,7.,Y)
        gate=fade(.187,.08,abs(abs(X)-3.05))*fade(11.,16.,Y)*fade(41.,38.,Y)
        high=fp.sat((portal+.85*lane+gate+stop)*(.73+.21*chips+.164*dust)*(1.-grid*.729-.22*wheel))
        mat=fp.mix(mat,np.array([.789,.778,.646]),high[:,:,None])
        # High-thrust exhaust affects the outer four corners only.
        port=np.hypot(abs(X)-7.76,abs(Y)-4.61)
        mat*=(1.-.176*fade(4.87,.67,port)*(1.+dust*.35))[:,:,None]
        img[k:k+len(Y)]=mat
    return png(1.055*fp.sat(img)**(1/2.4)-.055)
def surfaces():
    return {**leaf(),'T_Banks':fp.airfield(),'T_Vapour':fp.vapour(),'T_Alluvium':fp.plates(0),'T_Escarpment':fp.plates(1),
            'T_Qinghe':concrete(False),'T_Shiji':concrete(True)}

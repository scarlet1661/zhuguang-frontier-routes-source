"""Radiance of the unresolved disk behind the existing inertial catalogue.

A set of broken foreground lanes absorbs a much broader source distribution.
Stellar parallax, the depth of terrain and planets, and sun directions are still
handled by the runtime. There is no programmatic attachment to a vessel or port.
"""
import numpy as np
from PIL import Image
from inertial_veil import noise, smooth, field

def flux(u,v):
    lon=(u-.5)*(2*np.pi); lat=(v-.5)*np.pi
    # Real equatorial belt of the catalogue and a nearby inclined arm.
    cl=np.cos(lat)
    gal=np.arcsin(np.clip(.279962*np.sin(lon)*cl+.786894*np.cos(lon)*cl+.549926*np.sin(lat),-1,1))
    cut=smooth((1.47-abs(lat))/.58)
    arc=.27*np.sin(lon)-.087*np.cos(lon)-.064*np.sin(2*lon+.45)+.162*np.sin(3*lon-.02)
    x=u; y=v-.22*arc
    coarse=noise(u,v,12,29); ridge=noise(x,y,18,6)
    # Warped coordinates bend the smaller filaments around knots in the dust.
    da=.009*noise(x,y,16,31)+.0034*noise(x,y,42,27)+.0011*noise(x,y,144,4)+.00054*noise(x,y,362,91)
    db=.018*noise(x,y,22,8)+.0051*noise(x,y,58,1)+.0025*noise(x,y,162,12)+.00065*noise(x,y,512,35)
    a=x+da; b=y+db
    s=noise(a,b,48,14); t=noise(a,b,74,3)
    m=noise(a,b,138,17); n=noise(a,b,228,16)
    micro=noise(a,b,490,20)*.188+noise(a,b,950,24)*.137+noise(a,b,1770,30)*.097
    f=.50*s+.28*t+.22*m+.21*n+micro
    dust=.38*ridge+.53*noise(a,b,38,15)+.43*noise(a,b,96,21)+.31*noise(a,b,192,41)+micro*.87
    # The tangential path is hotter towards one end. The reverse side has
    # a scattered, torn blue ridge with just a few compact red emission fronts.
    near=.5+.5*np.cos(lon-.17)
    belt=lat-arc-.019*coarse
    q=belt+db*2.5-.033*f+.021*ridge
    path=np.exp(np.clip(.31*coarse+.36*ridge+.58*f,-2.2,1.34))
    depth=(np.exp(-15.*q*q)*.44+np.exp(-127.*q*q)*.68+np.exp(-630.*(q-.066+.024*dust)**2)*.74)
    body=np.exp(-13.*(belt+.06)**2)
    halo=np.exp(-4.2*belt*belt)
    core=np.exp(-2.4*(1.-np.cos(lon-.56)))*near
    rim=np.exp(-6.*(1-np.cos(lon+2.82)))
    # A narrow cold filament in front of scattered light. The blue optical
    # depth is larger; the lee side is redder before it falls into black.
    column=np.exp(np.clip(.77*dust-.12*coarse+.13*ridge,-2.35,1.44))
    cloud=belt-.045*dust+.058*ridge+db*1.30
    extinct=column*(.98*np.exp(-118.*(cloud+.027)**2)+.49*np.exp(-25*(cloud-.11)**2))
    extinct+=np.exp(-80.*(gal+.023*dust)**2)*column*.43
    trans=np.exp(-extinct)
    swath=(.52+.67*core+.16*rim)*depth*path
    sunward=core*(.29*body+.052*halo+.82*swath)
    # An off-axis young association. Break into filaments and arc segments.
    shroud=np.exp(-36.*(belt-.094+.032*ridge)**2)*rim
    shock=np.exp(-190.*(q-.106+.017*t)**2)*rim*np.exp(np.clip(.52*f+.52*s,-3.,1.4))
    old=(.30*body+.07*halo+.14*np.exp(-7*gal*gal))*(.61+.31*path)
    cold=old+.30*shroud+.47*shock+.51*swath
    front=(.92*near*core+.68*rim)*np.exp(-260.*(cloud+.11-.02*m)**2)*(.46+.54*smooth(.35-.6*coarse+.52*dust+.4*f))*path
    coral=(1.-trans)*np.minimum(2.,path)*.32*swath
    rgb=np.stack([
       .0019+cut*((cold*.030+sunward*.143+.093*front)*trans**.78+.038*coral),
       .0030+cut*((cold*.067+sunward*.081+.039*front)*trans+.019*coral),
       .0058+cut*((cold*.110+sunward*.041+.020*front)*trans**1.19+.019*coral)],axis=-1)
    density=cut*trans*(.29+1.42*old+.63*swath+1.25*depth+.6*sunward+.45*np.exp(-19*gal*gal))
    # A remote association embedded in a ragged shell. Integrate the extra
    # tangential path through a hollow layer instead of outlining its disk.
    def shell(l,p,r,red,blue):
        along=np.sin(lon-l)*cl
        across=np.sin(lat)*np.cos(p)-np.cos(lon-l)*cl*np.sin(p)
        x=along-.013*dust-.026*ridge+.006*m
        y=across-.021*f+.011*ridge+.006*t
        d=np.sqrt((x+.35*y)**2+.79*y*y)/r
        facing=smooth((np.cos(lon-l)-.3)*2.)
        d=d+.062*n+.068*dust
        tau=(np.sqrt(np.maximum(0.,1.12-d*d))-np.sqrt(np.maximum(0.,.915-d*d)))
        layer=np.exp(np.clip(.65*ridge+.71*f+.37*s,-2,1.3))
        hot=np.exp(-21.*((along+.043)**2+(across+.023)**2))
        glass=trans**.88*cut*facing
        wall=glass*tau*(.5+.42*layer)*smooth(.57-.31*dust-.36*f+.34*t)
        links=glass*layer*hot*depth
        heart=np.exp(-156*((along+.044)**2+(across-.019-.01*s)**2))
        light=glass*(.22+heart)*hot*path
        return (wall+links*.023)*red, (.72*light+.045*links)*blue
    a0,b0=shell(.64,.144,.158,.48,.81)
    a1,b1=shell(-2.87,.105,.135,1.22,.67)
    rgb=rgb*np.array([1.55,1.74,1.87],dtype='f')
    braid=smooth(.70+.42*t-.53*ridge+.18*f)
    rgb[:,:,0]+=.22*a0+.19*a1+.043*b0+.069*b1+.088*front*trans
    rgb[:,:,1]+=.37*a0+.31*a1+.094*b0+.165*b1+.16*braid*sunward*trans
    rgb[:,:,2]+=.44*a0+.40*a1+.266*b0+.279*b1+.23*braid*sunward*trans
    # Dark lanes read by extinction, not a uniform colour lift. Keep distinct
    # amber light on the thinner edges of the plane.
    amber=near*sunward*trans*smooth(.52+.32*s-.48*dust+.12*f)
    rgb[:,:,0]+=.178*amber
    rgb[:,:,1]+=.057*amber
    rgb[:,:,2]*=(1.-.21*smooth(2.*amber))
    contrast=.60+.44*smooth((rgb[:,:,1]-.016)*23.)
    rgb*=contrast[:,:,None]
    density+=4.7*(a0+a1+b0+b1)+.9*amber
    # Open clusters: line, diffuse scatter and an optically integrated core.
    for l,p,R,w in [(.681,.125,.038,1.),(.62,.150,.02,.32),(.49,.030,.026,.24),(-2.92,.156,.027,.96),(-2.832,.117,.015,.39),(-2.85,.167,.032,.27)]:
        a=cl*np.sin(lon-l);b=lat-p
        d=(a*a+b*b)/(R*R)
        sun=smooth(2.*np.cos(lon-l))*cut*trans**.63*w
        sub=sun*(np.exp(-d*.24)+2.8*np.exp(-d*1.75))
        density+=13.0*sub
        glow=.05*sub+sun*(.31*np.exp(-d*17.)+.72*np.exp(-d*115.))
        rgb[:,:,0]+=glow*.68
        rgb[:,:,1]+=glow*.82
        rgb[:,:,2]+=glow
    return rgb,density

def prepare(out,width=8192):
    h=width//2
    u=(.5+np.arange(width,dtype='f')[None,:])/width
    raw=np.empty((h,width,3),dtype='uint8')
    faint=0
    for y in range(0,h,32):
        v=(.5+np.arange(y,y+32,dtype='f')[:,None])/h
        L,rate=flux(u,v)
        rng=np.random.default_rng(81+y)
        p=rng.random(rate.shape,dtype='f')
        energy=np.maximum(0.,1.-p/(.044*rate+1.e-8))
        faint+=int((energy>0).sum())
        energy=energy**7*np.minimum(rate**.34,1.5)
        tint=rng.random(rate.shape,dtype='f')-.5
        for c,(a,b) in enumerate([(.143,.15),(.169,.0),(.185,-.17)]):
            L[:,:,c]+=(a+b*tint)*energy
        raw[y:y+32]=np.rint(255.*np.sqrt(np.clip(L/.58,0.,1.))).astype('uint8')
    field.cache_clear()
    # Apply a narrow angular reconstruction filter to faint unresolved stars
    # only in the map. The individually integrated catalogue stays independent.
    def smoothrow(a,b,c):
        return ((a.astype('uint16')+b.astype('uint16')*6+c.astype('uint16')+4)//8).astype('uint8')
    for y in range(0,h,64):
        patch=raw[y:y+64]
        patch[:]=smoothrow(np.roll(patch,1,axis=1),patch,np.roll(patch,-1,axis=1))
    for x in range(0,width,128):
        patch=raw[:,x:x+128]
        patch[1:-1]=smoothrow(patch[:-2],patch[1:-1],patch[2:])
    assert np.array_equal(raw[0,0],raw[0,-1]) and np.array_equal(raw[-1,0],raw[-1,-1])
    assert np.percentile(np.abs(raw[:,0].astype('i')-raw[:,-1].astype('i')),99)<38
    Image.fromarray(raw).save(out/'T_W01_Veil.png',compress_level=2)
    return dict(resolution=[width,h],faintSamples=faint)

"""Make an inertial, low-luminance sheet of dust and faint field stars.
The named W01 directions are separate analytic point sources. Longitude is
periodic and the sheet fades before the coordinate singularities at the poles.
"""
from functools import lru_cache
import numpy as np
from PIL import Image

@lru_cache(None)
def field(n,seed):
    return np.random.default_rng(2531 + seed*2281 + n).standard_normal((n//2,n),dtype=np.float32)
def noise(u,v,n,k):
    x=u*n
    y=v*(n//2)
    i=np.floor(x).astype(np.int32)
    j=np.floor(y).astype(np.int32)
    a=x-i.astype('f')
    b=y-j.astype('f')
    a=a*a*(3.-2.*a);b=b*b*(3.-2.*b)
    tiles=field(n,k)
    r=(i+1)%n;l=i%n;h=j%(n//2);t=(j+1)%(n//2)
    return (1-b)*((1-a)*tiles[h,l]+a*tiles[h,r])+b*((1-a)*tiles[t,l]+a*tiles[t,r])

def smooth(x):
    a=np.clip(x,0.,1.)
    return a*a*(3-2*a)

def flux(u,v):
    # A few filaments, patchy extinction in front of them. A ridge is
    # structured on more scales than its scattering envelope.
    lon=(u-.5)*(2*np.pi)
    lat=(v-.5)*np.pi
    cl=np.cos(lat)
    pole=.279962*np.sin(lon)*cl+.786894*np.cos(lon)*cl+.549926*np.sin(lat)
    band=np.arcsin(np.clip(pole,-1.,1.))
    gate=smooth((1.53-abs(lat))/.56)
    g=noise(u,v,10,1)
    h=noise(u,v,16,3)
    a=u+(.015*g+.0042*noise(u,v,42,2)+.0012*noise(u,v,160,4))*gate
    b=v+(.024*h+.006*noise(u,v,46,8)+.002*noise(u,v,120,3))*gate
    fine=noise(a,b,240,21)*.29+noise(a,b,570,19)*.19+noise(a,b,1110,26)*.119+noise(a,b,2200,20)*.076
    cumulus=noise(a,b,32,23)*.78+noise(a,b,64,9)*.48+noise(a,b,130,6)*.36+fine
    smoke=noise(a,b,44,14)*.61+noise(a,b,90,41)*.39+noise(a,b,156,11)*.36+fine*.92
    veil=np.exp(np.clip(.52*cumulus+.33*g,-3.,1.6))
    dust=np.exp(np.clip(.74*smoke+.42*h+.19*g,-3.,1.6))
    # The catalogue's galactic equator and a more local off-plane dust shelf.
    seam=lat-(.18+.32*np.sin(2*lon-.2)-.22*np.sin(lon)+.068*np.cos(4*lon+.4))
    rise=seam-.064*g-.028*h-.029*cumulus
    fog=gate*(.05+.30*np.exp(-3.8*seam**2)+.21*np.exp(-5.5*band**2))
    cloud=gate*(.18+.45*smooth(.58+.49*h+.14*g))*(.21+.79*veil)
    neb=cloud*(.62*np.exp(-9.4*rise**2)+1.23*np.exp(-38*rise**2)+.70*np.exp(-174*(rise-.058+.056*smoke)**2))
    dark=gate*np.exp(-12.4*(seam+.083-.058*cumulus)**2)*dust
    dark+=np.exp(-39.0*(band-.022*h+.026*smoke)**2)*dust*.87*gate
    sky=np.exp(-.67*dark)
    stars=np.exp(-17*band**2)*(.6+.25*veil)*gate
    # Cool reflected colour and just a few ochre/red hot edges. No hue ramp.
    gold=gate*(.69*np.exp(-67*(seam-.12-.036*cumulus)**2)+.58*np.exp(-97*(band+.035*smoke)**2))
    gold*=.10+.85*smooth(.24+.51*g-.25*h+.26*smoke)
    hot=gate*np.exp(-13*(seam+.14)**2)*smooth(.43*g-.49*h+.08)*np.minimum(veil,3.)
    scattered=sky*(fog*.47+.17*stars+.39*neb)
    reddened=(1.-sky)*(.24*stars+.057*neb)
    points=gate*sky*(.23+.76*stars+.32*neb)
    return np.stack([.0036+scattered*.039+.071*gold+.036*hot+.042*reddened,
                     .0051+scattered*.069+.052*gold+.017*hot+.026*reddened,
                     .0092+scattered*.105+.034*gold+.021*hot+.025*reddened],axis=-1),points

def prepare(out,width=4096):
    h=width//2
    u=(.5+np.arange(width,dtype='f')[None,:])/width
    rgb=np.empty((h,width,3),dtype='uint8')
    soft=0
    # Squared decoding leaves more steps for nearly black gradients.
    for i in range(0,h,64):
        v=(.5+np.arange(i,i+64,dtype='f')[:,None])/h
        f,points=flux(u,v)
        r=np.random.default_rng(601+int(i)).random((64,width),dtype='f')
        # Very faint, unresolved members. No overlapping catalog entry.
        weight=np.maximum(0,1.-r/(.022*points+.00001))
        soft+=int((weight>0).sum())
        f+=(weight**3*smooth((np.pi/2.-abs((v-.5)*np.pi))/.12))[:,:,None]*np.array([.055,.062,.071],dtype='f')
        rgb[i:i+64]=np.rint(np.sqrt(np.clip(f/.37,0,1))*255.).astype('uint8')
    field.cache_clear()
    assert np.array_equal(rgb[0,0],rgb[0,-1])
    assert np.array_equal(rgb[-1,0],rgb[-1,-1])
    assert np.max(np.abs(rgb[:,0].astype('i')-rgb[:,-1].astype('i'))) < 122
    Image.fromarray(rgb).save(out/'T_W01_Veil.png',compress_level=2)
    return dict(resolution=[width,h],faintSamples=soft)

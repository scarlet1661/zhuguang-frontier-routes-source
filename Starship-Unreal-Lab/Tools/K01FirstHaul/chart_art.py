"""Covers and preflight illustration from the live pier drawings and W01 height fields.
Author coordinates use 1440 px. No UI glyphs or state painted in the pictures.
"""
from math import pi, sqrt, sin, cos
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from enamel import uneven, color, mapink, Ink
import marine
from functools import lru_cache

def sat(x):
    return np.clip(x,0.,1.)

def step(a,b,x):
    p=sat((x-a)/(b-a))
    return p*p*(3-2*p)

def v(x):
    return np.array(color(x),np.float32)

def lerp(a,b,w):
    return a+(b-a)*w[...,None]

def add(a,b,w):
    a+=b*w[...,None]

def frame(a):
    return Image.fromarray(np.rint(np.clip(a,0,255)).astype('uint8'))

def veil(rng,w,h,k=1):
    # Rotated elliptical cloud of faint, broken dust behind the main light.
    x=np.arange(w,dtype='f')[None,:]/w
    y=np.arange(h,dtype='f')[:,None]/h
    m=x+.58*y
    d=(m-.82+.06*uneven(rng,w,h,.16*w,.27*h)+.018*uneven(rng,w,h,.033*w))
    cloud=np.zeros((h,w),'f')
    for i in range(7):
        cloud+=(.738**i)*uneven(rng,w,h,w*.061/(2**i),w*.123/(2**i))
    strength=step(.33,.68,x)
    a=lerp(v('03060d'),v('101e28'),step(.14,1.,m*.77))
    add(a,v('0c2032'),np.exp(-7.2*d*d)*(.43+strength*.46)*k)
    add(a,v('24393d'),np.exp(-51*d*d)*(.21+.13*cloud)*strength*k)
    add(a,v('eed3bb'),np.exp(-136*(d+.016)**2)*np.power(sat(.2+.107*cloud),2.42)*strength*k)
    a+=rng.standard_normal((h,w,1),dtype='f')*.85
    return a

def dust(rng,a,mult=1.0):
    h,w=a.shape[:2]
    f=w/1440.
    n=int(2900*mult)
    for px,py,p,t in rng.random((n,4)):
        x=px*w;y=py*h
        lum=(.08+.20*p+.85*(p**27))*(.33+.67*min(1.,px*1.9))
        clr=v('9dc9fc' if t<.48 else 'ffe1ab' if t>.83 else 'eaeeee')
        r=2 if p<.94 else round(7*f)+1
        ix=int(x);iy=int(y)
        u=max(0,ix-r);j=max(0,iy-r);e=min(ix+r+1,w);g=min(iy+r+1,h)
        rad2=(np.arange(u,e)[None,:]-x)**2+(np.arange(j,g)[:,None]-y)**2
        pulse=np.exp(-rad2/(.57+.20*f+.49*lum*f))
        if p>=.94:pulse+=.124*np.exp(-rad2/(1+6.67*f*f))*(lum**1.8)
        add(a[j:g,u:e],clr,lum*pulse)

@lru_cache(1)
def field():
    return np.asarray(Image.open(marine.make()))

def lookup(x,y):
    tex=field()
    h,w=tex.shape[:2]
    # Bilinear with wrap in longitude. This illustration stays off both poles.
    u=np.floor(x).astype('i');v=np.floor(y).astype('i')
    X=u&(w-1);Y=v&(h-1);X1=(X+1)&(w-1);Y1=(Y+1)&(h-1)
    dx=x-u.astype('f');dy=y-v.astype('f')
    def row(t):return lerp(tex[t,X].astype('f'),tex[t,X1],dx)
    return lerp(row(Y),row(Y1),dy)/255.

def sphere(a,rng,cx,cy,r,sx,alt,az,lon,lat,fx=1.,heat=1.):
    # Orthographic portrait from orbit. Both the line of the terminator and
    # the phase angle at the water's edge are evaluated on the ellipsoid.
    h,w=a.shape[:2]
    scale=1440/w
    x=(np.arange(w,dtype='f')[None,:]+.5)*scale
    y=(np.arange(h,dtype='f')[:,None]+.5)*scale
    sy=cy-sqrt(r*r-(cx-sx)**2)+alt
    cir=np.hypot(x-cx,y-cy)
    limb=cir-r
    ring=np.abs(limb)
    sun=np.hypot(x-sx,y-sy)
    intensity=np.exp(-sun*.0038)
    rim=(.49+.53*step(.04,.9,x/1440.))*(.88+.77*intensity)
    # Space-facing half of the atmosphere is translucent.
    add(a,v('154075'),np.exp(-ring*.037)*rim)
    add(a,v('4898f4'),np.exp(-ring*.169)*rim)
    add(a,v('6ebffc'),np.exp(-ring*.65)*rim)
    add(a,v('8a9fbb'),intensity*.15)
    # The latitudes are foreshortened into a thin sea of cloud at the rim.
    start=max(0,int((cy-r-2.)/scale))
    if start>=h:return
    inside=limb[start:]
    nx=(x-cx)/r
    ny=(y[start:]-cy)/r
    nz=np.sqrt(sat(1.-nx*nx-ny*ny))
    ct=nx*cos(az)+ny*sin(az);st=ny*cos(az)-nx*sin(az)
    u=8192*lon+1303.7973*np.arctan2(ct,nz+.016)
    k=4096*lat+1303.7973*np.arcsin(np.clip(st,-1,1))
    f=w/1440
    # Clouds from the current epoch forecast; relief in the same projection,
    # fine-scale structure is advected in the direction of the main front.
    nh=h-start
    sc=uneven(rng,w,nh,2.3*f,1.5*f)
    detail=uneven(rng,w,nh,6*f,2*f)*.7+.51*sc
    air=lookup(u,k); low=air[:,:,0]; high=air[:,:,1]; land=air[:,:,2]
    specks=lookup(2.75*u+k*.83+detail,2.6*k-u*.76)
    shadow=lookup(u+7.7+2*nz,k+9.9)[:,:,0]
    beach=step(.591,.628,land+detail*.006)
    clouds=step(.062,.874,.78*low+.17*specks[:,:,0]+.19*high+(.043*detail+.04*sc)*(.35+low))
    cloudshadow=step(.105,.713,shadow)
    lightDX=(sx-cx)/(r-alt)
    lightDY=(sy-cy)/(r-alt)
    sunaxis=nx*lightDX+ny*lightDY
    # A low sun skimming the limb leaves the foreground on the night side.
    day=sat(1.45*sunaxis-1.60*nz-.16)
    warm=step(.05,.88,day)*np.exp(-((x-sx+.13*(y[start:]-sy))/326.)**2)*heat
    skyTint=mapink(day,[(0,'112130'),(.29,'193850'),(.66,'306687'),(1,'709cc1')]).astype('f')
    soil=lerp(v('554137'),v('8c7258'),sat((land-.60)*3.1))
    water=lerp(v('0a1926'),v('2b5773'),day)
    bottom=lerp(water,soil,beach*.62)
    bottom*=((1.-cloudshadow*.56)*(.67+.34*day))[...,None]
    surf=lerp(v('132530'),v('9db4c4'),day)
    # Cloud banks have lit leading faces and self-shadowing toward the limb.
    face=np.clip((low-shadow)*1.86+.245*detail,-.72,.69)
    surf*=((1.04+.14*high+.12*specks[:,:,0]+face*.56)*(.86+day*.23))[...,None]
    add(surf,v('ffb55a'),warm*sat(.31+.93*face+.33*day))
    glint=((x-sx)*.0081+.0032*(y[start:]-sy))
    add(bottom,v('ffac59'),warm*sat(1.-beach)*np.exp(-glint*glint)*(.35+.24*detail+.59*day))
    land_view=lerp(bottom,surf,clouds)
    add(land_view,v('bbcbce'),high*day*.47)
    # Thin limb fades to blue first, then to the warm scattering of the main sun.
    land_view=lerp(land_view,skyTint,sat(.021+np.exp(-5.9*nz)*.93))
    add(land_view,v('2170ac'),np.exp(inside.clip(max=0)*.041)*(.66+.48*day))
    add(land_view,v('f88e45'),warm*np.exp(-4*nz)*.96)
    add(land_view,v('aadeff'),np.exp(inside.clip(max=0)*.391))
    a[start:]=lerp(a[start:],land_view,step(.68*scale,-.72*scale,inside))
    # Solar disc and compact glow. The atmosphere clips the disc itself.
    add(a,v('ee7735'),heat*(np.exp(-sun*.012)*.7+.14*intensity))
    add(a,v('ffcd88'),heat*(np.exp(-sun*.045)*1.7+np.exp(-sun*.16)*1.82))
    add(a,v('ffefc6'),step(8.4,6.8,sun)*step(-.6,.34,limb)*heat*2.7)
    sl=y-sy-(x-sx)*.015
    add(a,v('f9c379'),np.exp(-np.abs(sl)*.62-np.abs(x-sx)*.005)*.35*heat)
    # A quiet margin for the lettering. Keep the near limb as the bright edge.
    a*=step(-.12,.49,x)[...,None]*.75+.25
    a+=rng.standard_normal((h,w,1),dtype='f')*.714

def eclipse(width=2048,variant=0):
    w=width;h=w*9//16
    rng=np.random.default_rng(444101)
    a=veil(rng,w,h,.82)
    dust(rng,a)
    sphere(a,rng,*[(1620,2115,1740,677,-3.,-.91,.452,.565),
                    (1320,2590,2110,687,-7.,-.61,.83,.589),
                    (1860,1940,1720,796,1.,-.86,.777,.349)][variant])
    return negative(a)

def negative(a):
    # Per-channel soft shoulder keeps structure in the grazing specular lobe.
    a=a*.964
    excess=np.maximum(a-159.,0.)
    return frame(np.minimum(a,159.)+96.*(1.-np.exp(-excess/96.)))

def profile(name):
    z=Image.open(marine.OUT/'profiles96/solar'/(name+'.png')).convert('RGBA')
    return z

def crown():
    z=profile('haven')
    h,w=z.height,z.width
    x=np.arange(w,dtype='f')[None,:]/w
    y=np.arange(h,dtype='f')[:,None]/h
    dst=np.asarray(z.convert('RGB'),dtype='f')
    dst=np.maximum(0,dst-v('0a1012'))*v('ffefde')/226.
    dark=sat((166.-np.max(dst,axis=2))*.008)
    add(dst,v('071522'),(.55+.15*x)*dark)
    # Light carried over the limbs of the wheel. The real shutters provide the flare mask.
    cover=np.asarray(z.getchannel('A'))>64
    t=np.hypot(x-.097,(y-1.026)*.66)
    edge=cover&~(np.roll(cover,1,1)&np.roll(cover,-2,0))
    add(dst,v('ffce74'),step(.56,.14,t)*edge*.86)
    add(dst,v('ee8143'),np.exp(-(t*t)*19.)*.92)
    add(dst,v('ffc88a'),np.exp(-(t*t)*68.)*1.01)
    bright=sat((np.max(dst,axis=-1)-137.)/87.)
    add(dst,v('fed17b'),bright*step(.71,.09,x)*.43)
    add(dst,v('0f2337'),x**3*.56)
    out=negative(dst);out.putalpha(z.getchannel('A'))
    return out

PLATES=('haven','relay','meadow','agri','mines','outer')

def profile_panel(place,w=1536):
    # Long, lettered at runtime, including outposts we cannot inspect from orbit yet.
    # Drawing coordinates 1440 x 480. The active carrier, direction, price and
    # station state are deliberately kept out of the printed picture.
    idx=PLATES.index(place)
    h=w//3
    rng=np.random.default_rng(7768+idx)
    t=w/1440.
    y=np.arange(h,dtype='f')[:,None]/t
    x=np.arange(w,dtype='f')[None,:]/t
    a=veil(rng,w,h,.63)
    dust(rng,a,.69)
    if place=='haven':
        sphere(a,rng,2020,2140,1976,839,-14.,-.63,.614,.561,heat=.79)
    elif place in ('meadow','agri'):
        sphere(a,rng,1238,1960,1641 if place=='meadow' else 1931,1400,-5.,-.42,.822,.651,heat=.59)
        a*=np.array([.77,.95,.82],'f')
        add(a,v('1e583b'),step(400,1570,x)*.39)
    elif place in ('relay','outer'):
        # Relay: a plasma reflection on the darkward side of a small satellite.
        lon=.764 if place=='relay' else .531
        sphere(a,rng,1721,736,688,1333,-26.,-.88,lon,.484,heat=.183)
        arc=np.abs(np.hypot(x-1448,y-1220)-1223)
        add(a,v('397cad'),(.16+.31*uneven(rng,w,h,w*.099))*np.exp(-arc*.005))
        add(a,v('1f4c91'),np.exp(-np.abs(x-1045)/329.)*.42)
    elif place=='mines':
        sphere(a,rng,1450,1662,1641,821,-9.,-.31,.44,.469,heat=.94)
        b=a[:,:,0]*.28+a[:,:,1]*.56+a[:,:,2]*.16
        a=mapink(b/245.,[(0,'070e14'),(.24,'593b29'),(.58,'ca7347'),(.72,'f3a958'),(1,'fff4cb')]).astype('f')
    im=negative(a)
    ink=Ink(im,1440)
    if idx<3:
        z=profile(place)
        ww=[602,396,813][idx];xo=[680,796,554][idx]
        dst=np.asarray(z.convert('RGB'),dtype='f')
        nx=np.arange(z.width,dtype='f')[None,:]/z.width
        ny=np.arange(z.height,dtype='f')[:,None]/z.height
        if place=='haven':
            add(dst,v('fd9a45'),np.exp(-17*((nx-.27)**2+(ny-.86)**2))*.42)
            dst*=np.array([1.15,.979,.828],'f')
        if place=='meadow':
            # Long, pre-tensioned glass truss over the farms.
            pane=sat((dst[:,:,2]-dst[:,:,0]-9.)/67.)
            dst*=np.array([.924,1.,.905],'f')
            add(dst,v('80dc42'),pane*(.47+.25*ny))
            add(dst,v('ceb66a'),(.64*sat(nx**6+ny**2))**2)
        if place=='relay':
            add(dst,v('4389ba'),np.exp(-5.*((nx-.87)**2+(ny-.25)**2))*.49)
            add(dst,v('f59755'),np.exp(-9.*((nx-.06)**2+(ny-.17)**2))*.45)
        q=negative(dst*1.15);q.putalpha(z.getchannel('A'))
        mm=q.resize((round(ww*t),round(ww*t*q.height/q.width)),Image.Resampling.LANCZOS)
        yo=round((h-mm.height)*[.35,.47,.395][idx])
        im.paste(mm,(round(xo*t),yo),mm)
        if place=='relay':
            # A distant red warning beacon at the limb, separate from the array.
            ink.oval(773,127,3,'ffd6aa')
            ink.line([(768,127),(776,127)],'fdf5d8',.7)
            ink.oval(719,107,1.2,'88b2d8')
    else:
        # Surface and far-line dispatches: a plotted great circle and the
        # supply points, never a portrait of one of the unrelated orbital ports.
        for k in range(3):
            pts=[]
            for i in range(67):
                u=i/66.
                pts.append((344+1056*u,470-395*u-(142-k*34)*sin(pi*u)+42*k))
            ink.line(pts,'769ba2' if place!='mines' else 'dfa679',1.)
            for j in [16,29,51]:
                xx,yy=pts[j]
                ink.oval(xx,yy,3.54 if k==1 else 1.56,'fee6c0')
    # Keep a clear ink well for destination labels at all window sizes.
    a=np.asarray(im,dtype='f')
    mask=step(330,819,x)*.964+.036
    a=lerp(v(['0b1c26','10192a','11241f','0c2223','211a18','0b1723'][idx]),a,mask)
    add(a,v(['57371e','1a376d','2d5938','1c4334','52291e','1d3147'][idx]),(.063+.214*y/480.)*step(11,688,x)*step(1320,421,x))
    return frame(a)

def issue_art(folder):
    from enamel import porcelain
    main=eclipse(2048)
    main.save(folder/'T_Eclipse.png',compress_level=3)
    # A 3:2 brush independent of the planet. Station content is projected
    # at its original aspect by the HUD, not tied to the user's aspect ratio.
    crown().resize((1536,1024),Image.Resampling.LANCZOS).save(folder/'T_Crown.png',compress_level=3)
    porcelain(0,1936).resize((2048,2048),Image.Resampling.LANCZOS).save(folder/'T_Mural.png',compress_level=3)
    for port in PLATES:
        profile_panel(port,1536).resize((1152,384),Image.Resampling.LANCZOS).save(folder/('T_'+port.title()+'.png'),compress_level=3)


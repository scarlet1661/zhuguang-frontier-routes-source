"""Shared relief, local grain, catchments and workings of the two ground ports.
All distances in the settlement tangent frame, metres. No view-dependent scale.
The client & the GLB consume the same centimetre samples and colour raster.
"""
import numpy as np
from pathlib import Path
from PIL import Image
import io,hashlib


# Preserve the centimetre survey at the port, then widen the samples toward the
# long horizon. Every corner is within the port's 18 km swept-collision context.
R=11200
AX=np.r_[np.arange(0,1153,8),np.arange(1176,2281,24),
         np.arange(2328,4297,48),np.arange(4368,7321,72),np.arange(7440,11161,120),R].astype('i4')
AX=np.r_[-AX[:0:-1],AX]
assert AX.size%2==1 and (np.diff(AX)>0).all() and R*2**.5<18000.
N=2048
def grid_uv(x):
    # The central 2.3 km of a raster gets most of the texels. Do not duplicate
    # it, tile the collection cells or enlarge the settlements at distance.
    return .5+.5*np.sign(x)*np.interp(abs(x),[0,1152,2280,4296,7320,R],[0,.584,.726,.852,.937,1])
def raster_uv(u):
    return np.sign(u)*np.interp(abs(u),[0,.584,.726,.852,.937,1],[0,1152,2280,4296,7320,R]).astype('f')
def sat(t):return np.clip(t,0,1)
def fade(a,b,t):
    u=sat((t-a)/(b-a))
    return u*u*(3.-2.*u)
def frac(t):return t-np.floor(t)
def mix(a,b,t):return a+(b-a)*t
def dist(x,y,cx,cy):return np.hypot(x-cx,y-cy)
def ramp(x,y,points):
    ds=1e9
    for (sx,sy),(ex,ey) in zip(points,points[1:]):
        u,v=ex-sx,ey-sy
        f=sat(((x-sx)*u+(y-sy)*v)/(u*u+v*v))
        ds=np.minimum(ds,np.hypot(x-sx-u*f,y-sy-v*f))
    return ds
def sd(x,y,l,b,r,t):
    return np.maximum(np.maximum(l-x,x-r),np.maximum(b-y,y-t))
lut=np.random.default_rng(18251).uniform(-1,1,(256,256)).astype('f')
def rnd(ix,iy):
    return lut[iy.astype('i4')&255,ix.astype('i4')&255]
def noise(x,y,d,phase=0):
    u=(x*.839+y*.544)/d+phase
    v=(y*.839-x*.544)/d-phase*.73
    i,j=np.floor(u),np.floor(v)
    a,b=fade(0,1,u-i),fade(0,1,v-j)
    return mix(mix(rnd(i,j),rnd(i+1,j),a),mix(rnd(i,j+1),rnd(i+1,j+1),a),b)
def platform(m,x,y):
    # Vertical projection of the cleared yards, including their inbound paths.
    apr=sd(x,y,-113,-123,135,154)
    if m:
        return np.minimum.reduce([apr,sd(x,y,57,-40,237,65),sd(x,y,-116,27,170,226),
                                  sd(x,y,71,34,368,191),sd(x,y,52,-136,181,-8),sd(x,y,256,184,371,233)])
    return np.minimum.reduce([apr,sd(x,y,-84,-169,192,-37),sd(x,y,117,-147,344,89),
                              sd(x,y,48,37,306,177),sd(x,y,-99,123,73,174)])
def stream(x):return -532.+86*np.sin(x/224+.3)+63*np.sin(x/143)+33*np.cos(x/87)+.109*x
def strata(x,y):
    # Fault-controlled strike ridges. A bench 14m high spans 36-48m in plan;
    # a haul road enters at grade from the current crushing plant.
    u=x-789
    v=(y-411)*1.25
    r=np.sqrt(u*u+v*v+.05)+noise(x,y,122,32)*14+noise(x,y,63,9)*4
    upper=fade(1,68,r-171)
    f=(r-142)/46
    cut=np.maximum(0.,np.floor(f)+fade(.36,.82,frac(f)))*14.
    bank=fade(490,624,r)
    approach=209+31*np.sin((x-208)*.0062)+.25*(x-372)
    drive=np.hypot(y-approach,np.maximum(354-x,0))
    radial=.103*np.maximum(0,x-355)
    bed=14.+noise(x,y,67,11)*2.5
    top=np.minimum(bed+cut,164+noise(x,y,76,14)*15)
    top=mix(radial,top,fade(13,146,drive)*.995+.005)
    return r,f,top,bank,upper,drive
def density(x,y):
    # Coherent 0.2 to 8 km banks, not a view-centred particle layer.
    # The break on the river side is also the orbital approach through the deck.
    a=x+.389*y+710.*noise(x,y,1460,31)+130.*noise(x,y,391,62)
    b=y-.236*x-392.*noise(x,y,869,18)
    p=noise(a,b,4230,133)*.64+noise(a*.68,b,1466,16)*.461
    d=noise(a,b,621,87)*.326+noise(a,b,267,101)*.206
    d+=noise(a,b,112,145)*.119+noise(a,b,54,95)*.071
    core=(p+.277*d)
    return sat(fade(.054,.641,core+d*.634)*.733+fade(.16,.614,p+.55*d)*.314)*fade(1890,3700,np.hypot(x,y))

def vapour():
    # Neighbouring z planes use the same XY hash shifted by exactly one row of the lattice.
    q=np.random.default_rng(59731).integers(0,256,(256,256),dtype='u1')
    b=io.BytesIO()
    Image.fromarray(np.stack((q,np.roll(q,(-17,-37),axis=(0,1)),q),axis=-1)).save(b,format='PNG',compress_level=2)
    return b.getvalue()

def airfield(size=2048):
    # One field, fixed across cameras. Red is optical depth, green is
    # scattered light under the cap, blue is the exposed bright crest.
    u=(np.arange(size,dtype='f')+.5)*(62000./size)-31000.
    cloud=np.empty((size,size,3),'u1')
    for i in range(0,size,128):
        x,y=np.meshgrid(u,u[i:i+128]);r=np.hypot(x,y)
        fill=density(x,y)
        # QH local solar vector (east across the river, on the near hemisphere).
        gaps=density(x+142,y+293)
        light=.48*(1.-gaps)+.31*(1.-fill)+.135
        silver=.197+sat(fill-gaps+.2)*.65+.127*noise(x,y,463,39)
        cap=.51+.42*silver-.14*fill+.22*noise(x,y,753,16)+.153*noise(x,y,346,27)
        cloud[i:i+len(y)]=np.rint(sat(np.stack((fill*fade(30500,22170,r),light,cap),axis=2))*255.).astype('u1')
    b=io.BytesIO()
    Image.fromarray(cloud).save(b,format='PNG',compress_level=2)
    return b.getvalue()

def heights(m,x,y):
    # x,y broadcast to full tiles without geographic re-projection.
    n=noise(x,y,320,5);p=noise(x,y,131,23);q=noise(x,y,69,35)
    clean=platform(m,x,y)
    limit=np.maximum(abs(x),abs(y))
    if m:
        fault=x-.49*y+89*n+24*p
        f1=np.abs(np.sin((fault+85)/267))
        f2=np.abs(np.sin((y+.28*x-145+112*n-57*p)/405))
        ridge=102*(1.-f1)**1.72+93*(1.-f2)**1.5
        # Break the smooth weld between scarps into folded beds and scree.
        # The haul road and excavation subsequently carve through this mass.
        local=noise(x,y,46,51)+.551*noise(x,y,21,2)+.26*noise(x,y,12,53)
        seam=x*.19+y*.37+17.*p+.393*local
        gully=(1.-abs(np.sin(seam*.22)))**3
        detail=13*p+8*q+(7.8*local-4.8*gully)*(1.+.0025*ridge)
        mass=40+58*n+ridge+detail
        tier=mass/37.
        h=(mass+7.3*(fade(.36,.66,frac(tier))-frac(tier)))*fade(24,485,clean)
        # Freshly excavated benches are carved into a taller surrounding mass.
        r,f,pit,bank,upper,drive=strata(x,y)
        h=mix(pit,h,bank)
        road=ramp(x,y,[(271,171),(271,190),(298,221),(363,221),(393,218)])
        h*=fade(10,42,road)
        # The touchdown vector remains open to the west.
        h*=.14+.86*fade(46,224,abs(y)+.075*abs(x))
    else:
        d=abs(y-stream(x))
        # Low alluvial ground, then folding foothills with a winding break.
        z=np.maximum(abs(.94*x-.18*y+127*n),abs(y+.073*x+106*p))
        base=1.5+2.93*n+.76*p+.27*q
        h=base+fade(599,1172,z)*(39+42*n+21*p+8*q+48*(1-abs(noise(x,y,302,47)))**2)
        h*=fade(16,105,d)
        h+=3.1*fade(13,27,d)
    works=clean+1.44*p+1.65*q
    # Cut slopes for the mill and a low windbreak on the inhabited shore.
    # Keep an unraised strip either side of the service crossings.
    zone=fade(12,56,abs(y))*fade(5,67,abs(y-210)+np.maximum(255-x,0))
    if m:
        h=np.maximum(h,0)*fade(13,76,clean)+zone*fade(13,25,clean)*fade(12,41,works)*fade(116,47,works)*(6.6+3.2*p+3*q)
    else:
        gate=np.minimum.reduce([abs(y-156),abs(y+160),abs(x-252),abs(x+86),abs(y-45)])
        h=np.maximum(h,0)*fade(13,76,clean)+.985*fade(13,22,clean)*fade(10,26,works)*fade(55,30,works)*fade(7,37,gate)
    # Geodetic transition to the two different surfaces. The mine has less
    # than a third of the river world's curvature radius. Z is measured along
    # the pad normal. The inner physical colony remains planar at touchdown.
    away=fade(1435,3360,limit)
    d2=x.astype('f8')**2+y.astype('f8')**2
    radius=1800000. if m else 6000000.
    # Rationalized sagitta stays accurate at the metre grid near the origin.
    rr=radius+998.1
    drop=d2/(rr+np.sqrt(rr**2-d2))*fade(3999,7999,np.sqrt(d2))
    north=noise(x,y,3012,7)
    flank=noise(x,y,1371,39)
    ledge=noise(x,y,612,5)
    hill=noise(x,y,271,61)
    if m:
        # A family of oblique scarps and an older, lower bench. The mine
        # backs onto the cut face; it is not surrounded by a circular wall.
        strike=.851*x-.516*y+592*flank+193*ledge+73*hill
        fold=abs(np.sin((strike+484)*.000663))
        shelf=(.5+.5*np.cos((strike+317*north)*.00588))**2.8
        side=.5+.5*np.cos((.61*x+.87*y+817*flank)*.000994)
        high=66+88*flank+57*ledge+29*hill+42*shelf+14*q
        high+=((1.-fold)**.661)*(267.+428*side+176*north)+147*(1-abs(flank))
        high-=fade(1399,90,abs(y+.35*x-650*flank))*143
    else:
        # The near stream is a branch of a valley. Break the ridge with the
        # upstream contour rather than raising a crown around the viewpoint.
        valley=abs(y-stream(x)-away*(x*.09+327*ledge+722*flank))
        fold=abs(np.sin(.000747*(x+.302*y+691*flank+217*ledge)))
        side=.5+.5*np.cos(.000931*(y-x*.31+308*ledge))
        shoulder=(.201+side*.799)*((1.-fold)**1.419)
        high=29+102*flank+46*ledge+18*hill+5*q
        high+=385*shoulder+278*(.71+.29*north)*(1-abs(flank))**2
        high*=.106+.894*fade(39,982,valley)
        high*=fade(71,378,valley)
    # Valley interfluves, stone spurs and scree cuts. Keep the land clearing
    # and pad survey intact. Limit the finest detail to actual mesh resolution.
    notch=abs(noise(x+.11*y,y-.41*x,276.,73)+.41*noise(x,y,141.,90))
    cross=abs(noise(x+.216*y,y,144.,111))
    step=fade(45,524,high)*fade(9410,6157,limit)
    high+=step*((57 if m else 39)*(hill-.84*notch+.41*cross)+18.*p+18.*q)
    if m:
        high+=fade(264,664,high)*((.56-notch)*103.+52.*(1.-np.sin(.137*high)**2))
    else:
        high+=step*39.*fade(.18,.01,notch)*(cross+.29)
    h=mix(h,np.maximum(0,high),away)
    # Submerge the final row relative to the local body, including at corners.
    return mix(-2.08+h,-11.25,fade(9512,R-87,limit))-drop
def grid(m):
    x,y=np.meshgrid(AX.astype('f'),AX.astype('f'))
    z=np.rint(heights(m,x,y)*100).astype('<i4')
    # Use decimetric rock profiles away from the road network. Heights above
    # the farm remain representable exactly as floats in the GLB.
    far=abs(z)>23800
    z[far]=np.rint(z[far]*.04).astype('i4')*25
    assert (z[platform(m,x,y)<13]==-208).all()
    local=np.maximum(abs(x),abs(y))<=1300
    assert z[local].max()<30000 and z[local].min()==-208 and z.max()<156000
    assert (z[[0,-1],:]<=-1125).all() and (z[:,[0,-1]]<=-1125).all()
    assert z[(abs(y)<18)&(x<=77)&(x>=-325)].max()<2000
    return z

def skin(m,x,y):
    # Raster at a fixed ground sampling distance. Albedo is linear throughout.
    tex=noise(x,y,2.4,41)*.69+noise(x,y,8,10)*.50+noise(x,y,32,8)*.4
    rough=noise(x,y,163,2)+noise(x,y,58,8)*.35
    clean=platform(m,x,y)
    h=heights(m,x,y)
    def coat(a):return np.asarray(a,dtype='f')
    def dye(t):return t[...,None]
    def layer(b,c,w):return mix(b,c,dye(w))
    if not m:
        s=stream(x);d=abs(y-s+tex*1.46)
        fallow=coat([.155,.146,.073])
        lichen=coat([.054,.092,.042])
        bed=layer(lichen,fallow,sat(.42+rough*.65+.32*tex))
        grass=coat([.038,.072,.032])
        rock=coat([.161,.162,.129])
        bed=layer(bed,grass,fade(12,24,h+4*tex))
        bed=layer(bed,rock,fade(35,92,h+rough*18+9*tex))
        a=134.*np.floor((y+72)/134.)
        b=210+48*rnd(a,33-a)
        row=frac((y+72)/134.)
        u=(x+54+92*rnd(a,a-8))/b
        ix=np.floor(u);col=frac(u)
        course=rnd(ix,a)
        edge=np.minimum(b*np.minimum(col,1-col),134*np.minimum(row,1-row))
        # Rotations follow the head-ditch. Larger adjacent blocks share feed.
        p=np.floor(3.5+course*3.49).astype(int)
        crop=coat([[.198,.136,.06],[.092,.132,.044],[.22,.188,.076],
                   [.034,.083,.035],[.146,.155,.061],[.161,.1,.056],[.083,.116,.039]])[p]
        z=np.where(rnd(ix-12,a)>.12,x,y)
        rowdrip=np.cos(z*(.58+course*.141)+.56*rough)
        crop*=dye(1+.12*rowdrip+.076*tex+.147*rnd(ix+9,a))
        hedge=coat([.036,.066,.035])*dye(1.+.21*tex)
        canal=coat([.028,.053,.053])
        lane=coat([.212,.181,.121])
        stripe=layer(hedge,crop,fade(4,7,edge+tex*1.7))
        stripe=layer(stripe,lane,fade(2.9,1.1,edge+tex*.23)*.85)
        stripe=layer(stripe,canal,fade(3.6,1.3,134*np.minimum(row,1-row))*fade(-.12,.08,rnd(a,19-a)))
        boundary=fade(5,12,clean+tex*.93)*fade(12,5,h+tex*.69)*fade(32,56,d+rough*8)
        bed=layer(bed,stripe,boundary)
        bed=layer(bed,hedge,fade(44,20,d+rough*7))
        bed=layer(bed,coat([.234,.207,.123]),fade(17,13,d-tex*2))
        bed=layer(bed,coat([.03,.089,.088]),fade(13,9,d-rough*2))
        # Settling basins and inlet from the irrigation channel south of the houses.
        basin=np.minimum(sd(x,y,186,-207,236,-177),sd(x,y,243,-207,293,-177))
        intake=ramp(x,y,[(213,-194),(213,-168),(210,-154),(193,-144),(193,-99)])
        feeder=np.hypot(x-252,np.maximum(y+199,0)+np.minimum(y-s,0))
        bed=layer(bed,coat([.189,.17,.111]),fade(7,2,np.minimum(basin,np.minimum(intake,feeder))))
        bed=layer(bed,canal,fade(2,0,np.minimum(basin,np.minimum(intake,feeder)-2)))
        yard=coat([.151,.143,.106])*dye(1.+tex*.161+.123*rough)
    else:
        # Anhydrous strata, pale talus, darker fresh cuts following bench levels.
        f=np.sin(.172*h+.013*y-.00026*x+rough*4.53+1.54*tex)
        bed=layer(coat([.126,.102,.087]),coat([.301,.237,.169]),sat(.56+rough*.42-.126*f+.265*tex))
        bed=layer(bed,coat([.074,.064,.059]),fade(.54,.95,rough-.45*tex+.192*f)*.92)
        r,t,pit,bank,upper,drive=strata(x,y)
        step=sat(.65+np.sin(np.floor(t)*4.12)*.20+.171*tex)
        lip=layer(coat([.118,.096,.079]),coat([.361,.27,.172]),step)
        lip*=dye(.77+.26*fade(.79,.95,frac(t))-.172*fade(.33,.54,frac(t)))
        lip=layer(lip,coat([.09,.089,.083]),fade(192,159,r+19*tex))
        cut=upper*fade(6.1,-.9,abs((frac(t)-.125)*46))
        lip=layer(lip,coat([.379,.299,.215]),cut*.57)
        bed=layer(bed,lip,fade(559,478,r))
        road=np.minimum(drive,ramp(x,y,[(271,171),(271,190),(298,221),(363,221),(393,218)]))
        rut=.16*np.sin(road*1.24)*np.sin(road*1.71)
        bed=layer(bed,coat([.251,.221,.173])*dye(1+rut+.157*tex),
                  fade(8.6,6.5,road)*fade(834,767,x))
        yard=coat([.126,.11,.102])*dye(1.+.18*tex+.082*rough)
    bed=layer(bed,yard,fade(4,-3,clean+tex*1.68))
    edge=clean+3*rough+2*tex
    if m:
        line=ramp(x,y,[(271,171),(271,190),(298,221),(363,221),(393,218)])
        bed=layer(bed,coat([.091,.076,.064]),fade(3,1,abs(edge-11))*fade(9,26,line)*fade(14,72,abs(y)))
        bed=layer(bed,coat([.247,.201,.141]),fade(10,6,line)*fade(168,177,y))
    else:
        # Track along the collector ditch connecting western fields with
        # the extension of the north harvest lane, and southern service road.
        feed=np.minimum(ramp(x,y,[(-86,128),(-86,171),(-123,208),(-389,208),(-511,208),(-539,236),(-539,587)]),
                ramp(x,y,[(9,-160),(-129,-160),(-162,-193),(-481,-193),(-533,-141),(-533,203)]))
        bound=fade(5,2,abs(edge-9))*fade(7,23,feed)
        bed=layer(bed,coat([.051,.066,.032]),bound)
        bed=layer(bed,coat([.254,.204,.127]),fade(6,3,feed))
    beyond=fade(1444,2678,np.maximum(abs(x),abs(y)))
    top=noise(x,y,621,33)+.433*noise(x,y,166,52)+.24*rough
    veins=noise(x,y,1676,11)
    if m:
        # Exposed beds of ochre dust with ash-grey seams and pale rims.
        seam=np.cos(.066*h+.0033*x-.00571*y+1.82*top)
        far=layer(coat([.096,.078,.062]),coat([.388,.28,.19]),sat(.42+top*.43-.159*seam))
        far=layer(far,coat([.118,.113,.107]),fade(120,696,h+221*veins)*.85)
        far=layer(far,coat([.417,.337,.269]),fade(534,843,h+top*103)*.63)
    else:
        far=layer(coat([.028,.057,.037]),coat([.082,.121,.059]),sat(.449+.55*top+.155*veins))
        stone=layer(coat([.184,.182,.169]),coat([.302,.286,.249]),sat(.391+.294*top))
        far=layer(far,stone,fade(119,371,h+top*58+65*veins))
        river=abs(y-stream(x)-fade(1435,3360,np.maximum(abs(x),abs(y)))*(x*.09+327*noise(x,y,612,5)+722*noise(x,y,1371,39)))
        far=layer(far,coat([.193,.187,.116]),fade(92,36,river))
        far=layer(far,coat([.031,.089,.082]),fade(47,29,river))
    bed=layer(bed,far,beyond)
    if m:
        # Strata follow the cut face, including the near spur behind the mill.
        v=np.cos(.32*h+.024*x-.047*y+.69*rough+.21*tex)
        shale=fade(7,53,h)*fade(264,32,np.maximum(0,clean-810))
        bed*=dye(1.+shale*(.123*v-.165*fade(.14,.02,abs(v-.53))+.117*rough))
    else:
        # Same local solar direction as the cloud surfels. Clear the apron
        # rather than imprinting a sky shader over moving vehicles.
        shadow=density(x+1340,y+2766)
        bed*=dye(1.-.37*shadow*fade(44,380,clean))
    return bed*dye(1.+.117*tex+.083*rough)

def baked(m,size=N):
    v=raster_uv((np.arange(size,dtype='f')+.5)*(2./size)-1.)
    pixels=np.empty((size,size,3),'u1')
    for k in range(0,size,96):
        x,y=np.meshgrid(v,v[k:k+96])
        linear=skin(m,x,y)
        pixels[k:k+96]=np.rint(sat(1.055*np.maximum(linear,.0)**(1./2.4)-.055)*255.).astype('u1')
    b=io.BytesIO()
    Image.fromarray(pixels).save(b,format='PNG',compress_level=2)
    return b.getvalue()

def source():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def plates(m):
    from lookout import OUT
    tmp=OUT/'plates'
    tmp.mkdir(exist_ok=True)
    key=source()[:13]
    file=tmp/('district-%d-%s.png'%(m,key))
    check=file.with_suffix('.sha256')
    if file.exists() and check.exists():
        data=file.read_bytes()
        if hashlib.sha256(data).hexdigest()!=check.read_text():raise ValueError(file)
        return data
    data=baked(m)
    file.write_bytes(data)
    check.write_text(hashlib.sha256(data).hexdigest())
    return data

def arrays():
    def rows(z):return ',\n'.join(','.join(map(str,row)) for row in z)
    return {'SCAPE_EDGE':str(R),'SCAPE_N':str(len(AX)),'SCAPE_TANGENTS':rows([AX]),
        'SCAPE_UV':','.join(format(u,'.13f') for u in grid_uv(AX)),
        'PLAINS_CM':rows(grid(0)),'QUARRY_CM':rows(grid(1))}

if __name__=='__main__':
    for m in (0,1):
        a=grid(m)
        print(m,a.shape,a.min(),a.max(),len(plates(m)))

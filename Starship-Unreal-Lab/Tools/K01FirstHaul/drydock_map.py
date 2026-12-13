"""Full-scale plates, stencils and the wear pattern of a 96 by 48 m orbital slip.
Every point is a centimetre in FreightHangar. +Y leads to the working warehouse.
No photo layers. The pressure jambs, the gate rails, the 4 K-01 shoes and the
transfer mechanism share the centres used here. Heights are shallow tooling,
never used to move the wheels or increase the height of the floor.
"""
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE=4096
GATES=(-1,1)
SHOES=((-825,-370),(-825,370),(445,-180),(445,180))
def form(W,seed=424971):
    rng=random.Random(seed)
    k=W/9600
    def p(x,y):
        return (round((x+4800)*k),round((y+2400)*k))
    # Values are (steel ink, burnish, height, mask for paint/stencil)
    plate=Image.new('RGBA',(W,W//2),(54,108,54,0))
    d=ImageDraw.Draw(plate)
    def path(lst,mat,w=2):
        d.line([p(*xy) for xy in lst],fill=mat,width=max(1,round(w*k)),joint='curve')
    def poly(lst,mat):
        d.polygon([p(*xy) for xy in lst],fill=mat)
    def q(x,y,a,b,t=0):
        h=a*.5;v=b*.5
        return [(x-h+t,y-v),(x+h-t,y-v),(x+h,y-v+t),(x+h,y+v-t),
                (x+h-t,y+v),(x-h+t,y+v),(x-h,y+v-t),(x-h,y-v+t)]
    def r(x,y,w,h,t,m):
        poly(q(x,y,w,h,min(t,w*.41,h*.41)),m)
    def box(x,y,w,h,t,m,sz=3):
        ring=q(x,y,w,h,t);path(ring+ring[:1],m,sz)
    def disk(x,y,s,m):
        d.ellipse([p(x-s,y-s),p(x+s,y+s)],m)
    graphite=(59,89,39,0);joint=(46,59,21,0);alloy=(140,180,130,0)
    orange=(171,82,122,249);chalk=(197,74,129,61)
    dark=(72,115,90,0)
    def seam(x,y,w,h,t,z,detail,sides=True):
        r(x,y,w-1.2,h-1.2,t,graphite)
        r(x,y,w-4,h-4,t-2,(z-8,130,102,0))
        r(x,y,w-9,h-9,t-4,(z,detail,117,0))
        if sides:
            path([(x-w*.5+4,y+h*.5-t),(x-w*.5+4,y-h*.5+t)],(119,145,122,0),1.6)
            path([(x-w*.5+t,y-h*.5+3),(x+w*.5-t,y-h*.5+3)],(135,161,124,0),1.35)
    def dog(x,y,s=1.):
        # Recessed circular container lashing. Deep dark centre is only 13 cm.
        disk(x,y,16*s,(60,73,67,0))
        disk(x,y,13.6*s,(127,173,107,0))
        disk(x,y,9.2*s,joint)
        path([(x-8*s,y),(x+8*s,y)],alloy,3.8*s)
    def hitch(x,y):
        r(x,y,73,39,8,graphite);r(x,y,66,31,5,alloy)
        r(x,y,49,24,5,joint);r(x,y,15,24,0,(124,150,110,0))
    # Longitudinal stringers carry plate locks; seven pairs of cassettes between
    # each pair of load frames. 6 m inserts survive the lane boundary.
    for bay in range(-8,8):
        x=bay*600+300
        for side in GATES:
            for j,(y,h) in enumerate(((232,464),(666,404),(1082,428),(1510,428),(1934,420),(2272,256))):
                z=rng.randint(-6,6)+[121,119,111,105,82,83][j]
                b=rng.randrange(89,137)
                seam(x,y*side,600,h,13 if j<2 else 21,z,b)
                # Pulls sit in the long edges of every covered access trench.
                for s in GATES:
                    for e in GATES:
                        u=x+268*s;v=side*(y+e*(h/2-32))
                        if j in (2,3,5):dog(u,v,.70)
                        else:disk(u,v,4.6,(86,161,81,0))
                    if j==2:hitch(x+200*s,side*(y+152))
                if j==4:
                    for s in GATES:
                        u=x+s*146
                        seam(u,y*side,288,342,18,z+4,144,False)
                        for m in range(-12,13):
                            path([(u-114,y*side+m*12),(u+114,y*side+m*12)],dark,5.2)
            for e in (1725,2138):
                r(x,e*side,598,45,3,joint)
                r(x,e*side,587,34,3,(83,143,103,0))
                for m in range(-17,18):
                    r(x+m*16.4,e*side,6,22,2,graphite)
            r(x,1781*side,598,23,0,orange)
            r(x,1778*side,598,6,0,(198,143,124,244))
    for side in GATES:
        # The two sliding thresholds ride on a dark, aligned cross-slide.
        for x,w in ((4730,122),(4464,184),(3597,108),(1822,216)):
            x*=side
            r(x,0,w,3442,0,joint)
            for j in range(-5,5):
                u=j*344+172
                v=w-11
                seam(x,u,v,342,9,rng.randrange(75,92),156,False)
                if w>140:
                    for s in GATES:
                        path([(x+s*(v*.5-14),u-137),(x+s*(v*.5-14),u+137)],graphite,6.8)
                        disk(x+s*(v*.5-14),u+146,6,alloy)
                    r(x,u-75,22,58,5,(58,159,96,0))
                    r(x,u-81,12,34,3,alloy)
                    if abs(x)>4000:
                        for a in range(-6,7):
                            d0=u+a*24
                            path([(x-49,d0),(x+49,d0)],graphite,8)
                else:
                    r(x,u,w*.56,333,0,(80,144,113,0))
                    r(x,u,w*.17,333,0,(122,156,120,0))
                for e in GATES:r(x+e*(w*.5-5),u,6.8,340,0,alloy)
        for y in [-1,1]:
            # A broken landing centre line leaves the four pads and lift clear.
            for t in range(4):
                u=2022+409*t
                r(side*(u+101),y*335,258,10,1,chalk)
                r(side*(u+142),y*1152,318,16,1,orange)
                for m in range(4):r(side*(u+60*m),y*1194,12,31,0,chalk)
            for t in range(4):
                u=3902+t*104
                poly([(side*(u-34),y*256),(side*u,y*99),(side*(u+28),y*99),(side*(u-6),y*256)],chalk)
            for t in range(5):dog(side*(2060+318*t),y*880)
            # Chocks and two lines stand off the actual landing rectangle.
            s=side;t=y
            boundary=[(s*149,t*872),(s*1170,t*872),(s*1389,t*653),(s*1389,t*129)]
            path(boundary,(75,112,116,0),98);path(boundary,orange,31)
            path([(s*149,t*831),(s*1151,t*831),(s*1348,t*634),(s*1348,t*109)],chalk,6)
            path([(s*289,t*910),(s*1188,t*910),(s*1428,t*670),(s*1428,t*307)],dark,9)
            for i in range(3):
                x=side*(1050-110*i);a=y*873
                path([(x-28,a+y*26),(x+3,a-y*24)],dark,23)
            for u in range(4):dog(side*(310+239*u),y*779)
            for u in range(3):dog(side*1286,y*(184+154*u))
            # Alternating witness stripes at the deck cutout.
            for xx in (1436,1605):
                path([(s*xx,t*750),(s*xx,t*1450)],(80,124,116,0),10)
            for n in range(7):
                a=804+84*n
                path([(s*1454,t*(a+23)),(s*1587,t*(a-28))],chalk if n in (0,6) else (138,107,127,32),26)
        r(side*133,1552,39,1597,0,dark)
        r(side*133,1580,16,1542,0,orange)
        for n in range(9):r(side*163,889+n*178,15,66,1,chalk)
        for u in (141,220,299):
            r(side*u,2264,42,15,0,chalk)
        for u in (-335,0,335):
            r(side*1249,u,17,122,4,(202,156,121,64))
    # Four load bearing plates, the cart drives beside these, not across them.
    for x,y in SHOES:
        seam(x,y,254,178,31,79,158)
        seam(x,y,216,145,27,84,151)
        for s in GATES:
            path([(x+80*s,y-57),(x+101*s,y-35),(x+101*s,y+35),(x+80*s,y+57)],chalk,9)
            for t in GATES:disk(x+s*111,y+t*52,5,alloy)
    # Service route rather than a blanket of pedestrian crossings.
    for n in range(8):
        yy=953+118*n
        for t in GATES:r(t*1040,yy,166,53,1,(174,84,118,49))
    return plate

def noise(g,w,h,stepU,stepV=None):
    s,t=max(2,round(w/stepU)),max(2,round(h/(stepV or stepU)))
    tile=np.uint8(np.clip(g.normal(128,46,(t,s)),0,255))
    return (np.asarray(Image.fromarray(tile).resize((w,h),Image.Resampling.BICUBIC),np.float32)-128)/54

def bake(w=SIZE):
    h=w//2
    g=np.random.default_rng(88039)
    img=form(w*2)
    sugar,brush,high,idmap=[np.asarray(x.resize((w,h),Image.Resampling.BOX),np.float32) for x in img.split()]
    del img
    low=Image.fromarray(np.uint8(high))
    height=np.asarray(low.filter(ImageFilter.GaussianBlur(.54)),np.float32)
    u=np.linspace(-4800.,4800.,w,dtype=np.float32)[None,:];v=np.linspace(-2400.,2400.,h,dtype=np.float32)[:,None]
    coarse=noise(g,w,h,245)
    pit=noise(g,w,h,56)
    resp=noise(g,w,h,17)
    flake=noise(g,w,h,5)
    dust=noise(g,w,h,1)
    roller=noise(g,w,h,82,1)
    # Only the path made by the roller wheels. At the second turn the
    # transfer truck casts off to port, not to a generic square region.
    scuff=noise(g,w,h,2,46)
    side=np.abs(u+1.62*pit+1.43*resp+1.64*scuff)
    rub=np.exp(-((side-52.)/8.8)**2)*np.clip((v-575.)/120.,0,1)
    rub*=.93+.19*scuff+.14*flake+.3*roller
    for x,y in SHOES:
        ab=(u-x+.7*flake)/83
        cd=(v-y+1.7*roller)/61
        rub+=.56*np.exp(-(ab*ab+cd*cd)*1.31)*(1.+.33*pit+.25*resp+.22*roller)
    rub+=.41*np.exp(-((np.abs(v)+(.28*pit+.5*resp)-286.)/75.)**2)*np.clip((np.abs(u)-1620.)/355.,0,1)*np.clip((.88+.44*roller+.62*resp),0,1)
    # Losing grit near the wall; high polish below the tracks.
    groove=np.clip((114.-height)*.012,0,1.)
    rim=np.clip((height-np.asarray(low.filter(ImageFilter.GaussianBlur(2.)),np.float32))*.024,-.45,.35)
    fall=np.clip((np.abs(v)-1636)/760,0,1)
    wear=(4.1*coarse+4.44*pit+3.1*resp+2.5*flake+4.5*dust+2.1*roller-28.*rub-19.*fall-18.*groove)
    rough=188.-.382*brush+9*pit-3.3*coarse+7.2*flake+6.*dust+11.*groove-37.*rub-8.1*roller
    # Neutral stencil and warm colour band stay in separate masks.
    warn=np.clip((idmap-80.)/160.,0.,1.)
    white=np.clip((idmap/57.),0,1)*(1-warn)
    skip=np.clip((.51*flake+.16*resp+.37*dust+.12*scuff-.50)*1.72,0,1)*.69
    gaps=1.-np.clip(skip+.24*groove+.31*rub,.0,.99)
    sgn=warn*gaps
    ton=np.clip(white*gaps+sgn,0,1)
    luma=(sugar-30*ton+.83*wear+rim*28.)
    # Mill white and blue-grey steels. Render the ochre band in a separate
    # channel so the same engraved plate accepts each port's sign enamel.
    rust=np.clip((pit+resp*.6+flake*.4-.75)*.31,0,.71)*groove
    paint=np.clip(luma+.655*wear+55.*ton,21,236)
    glare=np.clip(rough+12*ton,67.,217.)
    as8=lambda *ch:Image.fromarray(np.uint8(np.clip(np.stack(ch,axis=-1),0,255)))
    orm=as8(paint,glare,sgn*255.,height)
    shade=np.asarray(low.filter(ImageFilter.GaussianBlur(.79)),np.float32)
    dy,dx=np.gradient((shade+.5*dust)*.0108)
    d=np.sqrt(dx*dx+dy*dy+1.)
    normal=as8(128.-dx*127./d,128.-dy*127./d,127.+127./d)
    steel=as8(118+12.0*pit+14*dust+7*flake+17*roller+66*rust,
              112+23.*flake+14.*roller-21*pit+12*dust+8*resp,
              106+17.*flake+20.*roller+19*scuff-12*pit)
    # A 2.4 m hot-rolled sample at 427 pixels/m, wrapped and blended across
    # each boundary. Microscopic breakup stays below the scale of the clamps.
    tile=np.asarray(steel.crop((91,134,1115,1158)),np.float32)
    for ax in [0,1]:
        tile=np.moveaxis(tile,ax,0)
        avg=.5*(tile[0]+tile[-1])
        for n in range(18):
            coef=(1.-n/18.)**2
            for end in (n,-1-n):tile[end]=tile[end]*(1.-coef)+avg*coef
        tile=np.moveaxis(tile,0,ax)
    return orm,normal,Image.fromarray(np.uint8(tile))

def issue(root):
    for img,asset in zip(bake(),('T_FlightDeck','T_Cast','T_Scale')):
        img.save(root/(asset+'.png'),compress_level=1)
def proof():
    import io,base64
    orm,nrm,tile=bake(2048)
    t=np.asarray(orm,np.float32)
    pix=(t[:,:,0:1]*np.array((.936,.991,1.02))+3.7)*(1.-t[:,:,2:3]*np.array((-.23,.14,.71))/255)
    shot=Image.fromarray(np.uint8(np.clip(pix,0,255))).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    s=io.BytesIO()
    shot.resize((1240,620),Image.Resampling.LANCZOS).save(s,'jpeg',quality=91)
    print(base64.b64encode(s.getvalue()).decode())
if __name__=='__main__':
    proof()

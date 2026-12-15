"""K-01 working paint and pressed service skins, in cm on the real ship.

RGB paint, roughness / revealed metal, calibrated relief slope, first surface
depth and coverage. No colour baked into the glass, articulating gear or stairs.
"""
import io,sys,base64,math,random
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps
from shipwright import scans,PLAN,package,PARTS
TILES=[(0,0,13/12),(0,1536,5/3),(0,2496,5/3),(0,3456,10/9),(2048,3456,10/9),(2560,0,.625)]
assert len(TILES)==len(PLAN)
# Roughness is encoded as a positive brush index. < 60 is dressed metal.
IVORY=(217,211,193,135)
BONE=(198,194,180,154)
MILK=(235,231,211,140)
SAGE=(143,152,135,150)
REED=(124,135,122,145)
RAIN=(114,126,123,150)
CLAY=(161,166,151,169)
SILT=(186,185,166,141)
SLATE=(81,88,89,143)
EDGE=(85,90,87,49)
IRON=(123,132,131,48)
ALLOY=(188,193,186,32)
INK=(53,59,59,160)
LINER=(40,45,46,192)
GRIP=(64,68,68,185)
WELL=(29,30,27,203)
SEAL=(53,56,52,178)
GOLD=(221,147,51,136)
HONEY=(244,173,65,127)
RUST=(168,84,46,141)
EMBER=(192,81,44,182)
TIRE=(39,43,43,181)
TAGS=['','mat_0237','mat_0239','mat_0241','mat_k01port','mat_k01starboardhull','mat_k01stern','K01_Sage','K01_Ivory','K01_Graphite','K01_VentWell','K01_SocketMatte','mat_0236','mat_0238','K01_SkirtMetal','K01_FootSteel','K01_PressFrame','K01_WindowSeal','K01_SageFrame','K01_Plenum','K01_SafetyOchre','K01_PanelPaint','K01_CastSlate','K01_TrimSteel','K01_PumpSatin']
COATS=[INK,IVORY,IVORY,BONE,IVORY,IVORY,SLATE,SAGE,IVORY,GRIP,LINER,SEAL,CLAY,IRON,SLATE,EDGE,BONE,TIRE,SAGE,WELL,GOLD,BONE,SLATE,ALLOY,IRON]
@lru_cache
def glyph(word,font):
    face=ImageFont.truetype('C:/Windows/Fonts/'+font,110)
    box=face.getbbox(word)
    typ=Image.new('L',(box[2]-box[0],box[3]-box[1]),0)
    ImageDraw.Draw(typ).text((-box[0],-box[1]),word,font=face,fill=255)
    return typ.crop(typ.getbbox())

def clipper(x,y,w,h,k):
    dx,dy=w*.5,h*.5;k=min(dx,dy,k)
    return [(x-dx+k,y+dy),(x+dx-k,y+dy),(x+dx,y+dy-k),(x+dx,y-dy+k),
            (x+dx-k,y-dy),(x-dx+k,y-dy),(x-dx,y-dy+k),(x-dx,y+dy-k)]
def shrink(pts,d):
    p=np.array(pts,float)
    a=np.roll(p,-1,axis=0)-p
    n=a[:,::-1]*np.array([1.,-1.])
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1.e-10)
    if (p*n).sum()>0:n*=-1
    return [(q+(n[i]+n[i-1])*d/max(.1,1+np.dot(n[i],n[i-1]))).tolist() for i,q in enumerate(p)]

class Skin:
    def __init__(self,shape,view,mag,samples=2):
        self.view=view
        self.mult=mag
        self.x,self.y=PLAN[view][4:6]
        self.size=tuple(k*samples for k in shape[::-1])
        self.samples=samples
        self.finish=Image.new('RGBA',self.size,(0,0,0,0))
        self.h=Image.new('L',self.size,128)
        self.draw=ImageDraw.Draw(self.finish)
        self.emboss=ImageDraw.Draw(self.h)
    def pt(self,x,y):return round((x-self.x)*self.mult),round((self.y-y)*self.mult)
    def poly(self,pts,tone,level=None):
        pts=[self.pt(*p) for p in pts]
        if tone is not None:self.draw.polygon(pts,tone)
        if level is not None:self.emboss.polygon(pts,level)
    def stroke(self,pts,tone,d=1,level=None):
        # A pixel-wide diagonal drawn by line() is not a constant-width
        # groove. Rasterize a swept disc at its actual width, with shared
        # circular shoulders through bends. Only on pressed hulls.
        if self.samples>2 and len(pts)>=2:
            pts=np.asarray(pts,dtype=float)
            half=.5*d
            for a,b in zip(pts,pts[1:]):
                dx,dy=b-a
                if abs(dx)+abs(dy)<1.e-7:continue
                t=np.array([-dy,dx])*(half/math.hypot(dx,dy))
                self.poly((a+t,b+t,b-t,a-t),tone,level)
            for x,y in pts:self.disk(x,y,half,tone,level)
            return
        coords=[self.pt(*p) for p in pts]
        w=max(1,round(d*self.mult))
        if tone is not None:self.draw.line(coords,tone,w,joint='curve')
        if level is not None:self.emboss.line(coords,level,w,joint='curve')
    def box(self,x,y,w,h,tone,level=None,cut=0):
        self.poly(clipper(x,y,w,h,cut),tone,level)
    def disk(self,x,y,r,tone,level=None):
        p=[self.pt(x-r,y+r),self.pt(x+r,y-r)]
        if tone:self.draw.ellipse(p,tone)
        if level is not None:self.emboss.ellipse(p,level)
    def code(self,word,x,y,w,h,tone=INK,*,angle=0,font='bahnschrift.ttf',split=False):
        size=tuple(max(1,int(i*self.mult)) for i in (w,h))
        label=glyph(word,font if word.isascii() else 'msyhbd.ttc').resize(size,Image.Resampling.LANCZOS)
        if split:
            d=ImageDraw.Draw(label)
            for k in [.318,.714]:
                u=round(label.height*k)
                d.line((0,u,label.width,u),0,max(1,round(label.height*.022)))
        if angle:label=label.rotate(angle,expand=True)
        if self.view in (1,3):label=ImageOps.mirror(label)
        p=self.pt(x,y)
        self.finish.paste(tone,(p[0]-label.width//2,p[1]-label.height//2,p[0]-label.width//2+label.width,p[1]-label.height//2+label.height),label)
    def seam(self,coords,*,scale=1,hard=False):
        self.stroke([(x+.28*scale,y-.46*scale) for x,y in coords],SILT if not hard else IRON,2.9*scale,135)
        self.stroke(coords,SLATE if not hard else LINER,1.14*scale,65)
    def coin(self,x,z,r=1.76,dark=False):
        self.disk(x,z,r*1.19,EDGE if not dark else WELL,72)
        self.disk(x,z,r*.78,ALLOY if not dark else IRON,115)
        self.stroke([(x-r*.51,z-r*.21),(x+r*.51,z+r*.21)],INK,r*.29,102)
    def lock(self,x,z,vertical=False):
        for w,h,c,m in [(15,6.9,ALLOY,151),(14,5.9,WELL,62),(9.8,4.45,IRON,96),(8.9,2.7,SILT,130)]:
            if vertical:w,h=h,w
            self.box(x,z,w,h,c,m,1.2)
    def lid(self,p,tone=None,s=1,m=128,fasteners=False):
        # Compression gasket, pressed return and body of the replaceable piece.
        if tone:
            self.poly(p,SILT if m>=128 else IRON,132)
            self.poly(shrink(p,.77*s),INK,64)
            self.poly(shrink(p,2.02*s),tone,m)
        else:self.seam(p+[p[0]],scale=s)
        if fasteners:
            q=shrink(p,5*s)
            for i,(x,y) in enumerate(q):
                if i%2==0:self.coin(x,y,1.43*s)
    def port(self,x,z,r,inner=GRIP):
        for scale,c,h in ((1.09,ALLOY,148),(1,SEAL,69),(.91,IRON,110),(.73,LINER,78),(.67,inner,91)):
            self.disk(x,z,scale*r,c,h)
        for i in range(4):
            a=(i+.5)*math.pi/2
            self.disk(x+r*.815*math.cos(a),z+r*.815*math.sin(a),r*.043,WELL,92)
    def tie(self,x,z,r=7):
        self.port(x,z,r,EDGE)
        self.stroke([(x-r*.52,z),(x+r*.52,z)],IRON,r*.31,126)
        self.stroke([(x-r*.42,z+r*.13),(x+r*.42,z+r*.13)],ALLOY,r*.09,128)
    def stripe(self,x,z,n=3,c=GOLD,r=1):
        for k in range(n):
            a=x+11*r*(k-.5*(n-1))
            self.poly([(a-7*r,z+5*r),(a,z+5*r),(a+7*r,z-5*r),(a,z-5*r)],c)
    def docket(self,x,z,txt,s=1,dark=False):
        self.box(x,z,33*s,14*s,INK if not dark else BONE,cut=.6)
        a=1 if self.view in (1,3) else -1
        self.box(x+12.9*s*a,z,4*s,11*s,HONEY)
        self.code(txt,x-2.5*s*a,z+2.7*s,22*s,4.5*s,MILK if not dark else INK)
        for i,w in enumerate([20,13,18]):
            self.box(x-2.5*s*a,z-(i*1.38+.7)*s,w*s,.68*s,SILT if not dark else INK)
    def station(self,x,z,w,h,c,mark=''):
        self.lid(clipper(x,z,w,h,min(7,h*.17)),c,.87,122,True)
        if w>30 and h>19:
            self.lock(x,z-h/2+7)
        if mark:self.docket(x,z+h/2-10,mark,.62)
    def studline(self,a,b,gap=46,r=1.18):
        n=max(1,int(math.dist(a,b)/gap))
        for i in range(n+1):
            t=i/n
            self.coin(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),r)

def flank(d):
    """Shear webs meet the landing strut and the service step at the deck break."""
    port=d.view==1
    # A graphite chine, burnished skid, and replaceable ivory bumper.
    d.poly([(-1220,-16),(-142,-16),(-104,13),(612,13),(638,-10),(876,-10),(926,10),
            (1098,10),(1098,-149),(-1220,-149)],SLATE)
    d.stroke([(-932,-30),(-207,-30),(-154,7),(-102,7)],EDGE,8,110)
    d.stroke([(151,6),(255,6),(271,-10),(522,-10),(547,7),(854,7)],SEAL,4,74)
    d.stroke([(550,20),(852,20),(888,42)],IRON,6,133)
    for i in [(-914,-791),(-762,-602),(-575,-411),(-389,-203)]:
        a,b=i
        d.box((a+b)/2,-8,b-a,30,CLAY,cut=4)
        d.seam([(a,7),(a+4,11),(b-5,11),(b,6)],scale=.7)
        for t in (a+10,b-10):d.coin(t,-10)
    d.box(-865,-7,62,4,CLAY)
    for x in (275,467,604,703,802):
        z=30 if x>582 else 48
        d.seam([(x+6,z-12),(x,z-6),(x,z+18)],scale=.83)
        d.coin(x+9,z+10)
    d.stripe(764,36,3,r=1.21)
    d.studline((-516,-6),(-435,-6),36)
    # Side window return and inspection port. The window seal is not repainted.
    d.lid([(690,151),(707,151),(852,80),(852,63),(695,63),(690,70)],BONE,.87,120,True)
    d.lock(707,108,True)
    d.seam([(659,49),(659,165),(668,179),(701,179)],scale=1.15)
    d.docket(746,83,'LIFT',.56)
    d.box(823,-33,70,21,EDGE,103,4)
    d.studline((798,-33),(848,-33),16,1.53)
    # Fixed shoulder outer truss and forward removable fairing.
    d.stroke([(-946,22),(-946,168),(-928,180)],RAIN,7)
    d.seam([(-940,14),(-940,168),(-923,181)],scale=.95)
    d.lid(clipper(-973,93,47,120,9),RAIN,1,119,True)
    d.port(-973,119,12)
    d.box(-973,85,17,10,GRIP,99,2)
    d.docket(-974,61,'V-6',.68,True)
    # Inboard shoulder land and small access door have actual mesh cut lines.
    d.seam([(-895,210),(-828,210),(-800,222)],scale=.73)
    d.seam([(-407,245),(-394,232),(-276,232),(-239,195),(-239,46),(-222,29),(-171,29)],scale=.84)
    d.stroke([(-799,229),(-757,229),(-735,245),(-721,245)],SILT,5)
    d.poly([(-726,232),(-666,232),(-652,246),(-666,260),(-726,260)],REED)
    d.docket(-678,246,'HF-2',.84,True)
    d.studline((-754,211),(-498,211),47)
    d.code('02' if port else '01',-515,247,60,30,SILT,font='bahnschrift.ttf',split=True)
    d.box(-430,250,55,9,REED)
    d.stripe(-436,250,4,c=SILT,r=.57)
    x=-339 if port else -317
    d.docket(x,146,'SERVICE',.97)
    d.lock(x,68)
    d.tie(-207,109,7)
    d.tie(-880,195,5.3)
    d.box(-204,159,16,44,REED,cut=5)
    d.stripe(-204,160,1,c=GOLD,r=1.08)
    if not port:
        # Clear the E2-A pump centre and keep each radial sector continuous.
        d.box(-560,83,56,9,REED,cut=2)
        d.docket(-569,97,'RECOVERY',.91)
        d.code('C-4',-505,91,28,14,SILT)
        for x,y in [(-731,156),(-591,177),(-482,175),(-502,48),(-679,37),(-847,67)]:
            d.coin(x,y,1.68,True)
        d.docket(-834,150,'PRESS',.72,True)
        d.seam([(-176,-12),(-174,173),(-182,190),(-182,261),(-158,280)],scale=.85)
    else:
        d.docket(-768,40,'P-L',.68)
        d.box(-610,37,119,5,IRON,123)
    # A continuous cream band behind panels ties the roof to the main frames.
    d.seam([(166,101),(192,101),(212,118),(551,118),(578,96),(634,96)],scale=.87)
    d.stroke([(225,94),(539,94)],SILT,7)
    d.studline((228,100),(536,100),57,1.06)
    d.seam([(638,71),(638,208),(646,219),(646,290)],scale=1.22)
    d.stroke([(635,74),(635,183)],BONE,5)
    d.docket(571,182,'RCS',.66)
    d.box(586,227,72,17,BONE,cut=5)
    d.stroke([(559,220),(572,212)],GOLD,4)
    d.coin(625,121)
    if port:
        # Leave the independent companionway at X326..404 completely clear.
        d.seam([(-144,103),(-144,257),(-123,278),(304,278),(315,268),(315,96)],scale=1.18)
        d.poly([(-141,243),(-119,265),(124,265),(141,248),(141,129),(-141,129)],BONE)
        d.lid([(-128,230),(-107,251),(111,251),(126,236),(126,152),(112,138),(-118,138),(-128,148)],CLAY,1.05,109,True)
        d.poly([(-121,201),(-100,224),(-100,241),(-108,241),(-121,226)],GOLD)
        d.lock(-109,175,True)
        d.lock(109,175,True)
        d.studline((-84,241),(90,241),47,1.1)
        d.tie(-71,167,7.7)
        d.tie(74,167,7.7)
        d.box(0,179,80,34,REED,125,4)
        d.lid(clipper(-6,180,53,25,2),RAIN,.73,111)
        d.docket(-6,180,'NODE  4',.82,True)
        d.code('地勤接口',0,215,64,13,INK)
        d.seam([(-130,75),(-104,95),(150,95),(150,243),(179,271),(179,325)],scale=.89)
        d.poly([(-150,125),(130,125),(157,149),(301,149),(301,137),(165,137),(135,108),(-150,108)],GOLD)
        d.box(-126,117,9,17,INK)
        d.box(-112,117,5,17,INK)
        d.box(314,191,5,156,REED)
        d.code('K-01',235,209,126,49,INK,font='bahnschrift.ttf')
        d.code('K E S T R E L',236,168,91,10,SLATE)
        d.studline((166,112),(283,112),39)
        d.stroke([(408,267),(421,280),(498,280),(537,255),(537,149),(515,127),(414,127)],RAIN,1.85,84)
        d.lid(clipper(467,193,104,76,12),BONE,.88,116,True)
        d.docket(465,207,'B-02',1.08)
        d.lock(467,170)
        d.box(422,239,24,7,HONEY)
        d.docket(433,144,'STEP',.65)
        d.stripe(487,145,3,r=.58)
        d.stroke([(308,279),(400,279)],SILT,5)
        d.studline((-106,288),(112,288),65)
        d.box(-28,46,177,14,BONE,cut=5)
        for x in [-100,40]:d.coin(x,46)
    else:
        d.poly([(156,266),(180,297),(196,297),(196,145),(180,128),(156,128)],BONE)
        d.seam([(168,85),(168,254),(191,277),(407,277),(428,297),(428,342)],scale=.94)
        d.studline((214,265),(396,265),54,1.05)
        d.code('K-01',300,210,156,61,INK,font='bahnschrift.ttf')
        d.code('K E S T R E L',299,162,104,10,SLATE)
        d.poly([(177,152),(203,152),(223,140),(606,140),(606,126),(222,126),(199,137),(177,137)],GOLD)
        d.box(588,133,6,14,INK)
        d.box(598,133,3,14,INK)
        d.lid([(420,264),(490,264),(525,247),(525,175),(512,162),(430,162),(411,181),(411,255)],BONE,.98,117,True)
        d.docket(468,218,'A-04',1.11)
        d.lock(468,184)
        d.studline((189,238),(189,167),40)
        d.stripe(194,125,2,r=.72)
        d.seam([(124,296),(94,314),(-121,314),(-138,289)],scale=.77)
        for x in [-116,116]:d.tie(x,288,5)
        d.code('1A',-57,291,36,19,SLATE)
        d.code('登船口',5,291,58,17,INK)
        d.stripe(65,291,3,c=GOLD,r=1.0)
        d.stroke([(-142,1),(-142,143)],BONE,8)
        d.box(-146,97,6,31,HONEY)
        d.docket(142,44,'CAB',.65)

def dorsal(d,*,carrier=False):
    # Forward shoulder, cap over the ventilators, pressure deck, motor housing.
    for s in (-1,1):
        def side(points):
            return [(x,y*s) for x,y in points]
        def seam(p,k=1):
            d.seam(side(p),scale=k)
        seam([(-1101,311),(-1091,364),(-1094,515),(-1073,536),(-1073,619),(-988,644)])
        seam([(-923,633),(-902,605),(-902,412),(-862,372),(-851,311)],.85)
        d.studline((-911,424*s),(-911,573*s),58,1.68)
        d.docket(-1010,556*s,'HOT',1.02)
        d.stripe(-982,581*s,2,r=1.15)
        d.tie(-1004,469*s,9.8)
        d.docket(-1035,234*s,'L-28',.81)
        seam([(-854,265),(-851,307),(-426,302),(-410,283)],.92)
        # Retain the tapered shape of the main maintenance blanket.
        seam([(-776,376),(-756,508),(-724,534),(-520,467),(-479,416),(-410,393)],.95)
        d.stroke(side([(-754,521),(-713,510)]),GOLD,10)
        d.docket(-588,410*s,'C-14',1.13,True)
        d.tie(-709,409*s,8.7)
        d.studline((-717,497*s),(-550,443*s),39,1.62)
        d.stroke(side([(-416,362),(-265,360),(-226,384)]),CLAY,13)
        seam([(-788,47),(-788,166),(-762,189),(-613,189),(-554,171),(-518,131)],.84)
        d.studline((-746,213*s),(-621,213*s),33,1.03)
        seam([(-425,0),(-425,132),(-460,165),(-480,210),(-604,261),(-651,341)])
        d.docket(-554,114*s,'ACCESS',.78,True)
        seam([(-148,0),(-148,105),(-128,126),(-128,295),(-110,311)])
        d.box(-135,224*s,5,108,CLAY)
        for x in (-415,-139):
            d.studline((x,147*s),(x,280*s),33,1.31)
        d.stripe(-252,309*s,6,r=.87)
        # A continuous outer service walk with frost-grit treads. Keep the
        # exhaust wells and live mounting strips clean.
        seam([(166,347),(164,313),(123,269),(123,157),(159,121),(427,121),(459,109),(613,109)])
        d.stroke(side([(169,315),(190,328),(434,328),(489,311)]),SILT,9)
        d.studline((204,319*s),(420,319*s),54)
        d.lid(side([(235,264),(249,278),(311,278),(350,244),(350,179),(340,170),(247,170),(235,182)]),BONE,.82,117,True)
        d.lock(292,190*s)
        d.docket(278,239*s,'01' if s>0 else '02',.97)
        d.docket(446,167*s,'RCS',1.01)
        d.stroke(side([(349,279),(353,285),(374,285)]),GOLD,8)
        seam([(466,262),(493,245),(492,184),(518,158),(546,158)])
        seam([(590,22),(590,172),(604,186),(604,286),(639,321)],.95)
        d.tie(551,113*s,8)
        for x in range(-74,111,31):
            d.box(x,87*s,22,55,REED,125,2)
            for t in range(5):d.box(x,(68+t*9)*s,18,5,RAIN,133)
        d.stroke(side([(-86,54),(89,54),(124,19)]),GOLD,4)
        seam([(100,296),(67,274),(33,274)])
        d.studline((-92,129*s),(92,129*s),37)
        d.docket(-35,145*s,'STEP',.9)
        d.stripe(60,146*s,4,r=.67)
        d.seam(side([(784,222),(827,202),(845,174)]))
        d.studline((908,133*s),(966,100*s),30)
    d.lid(clipper(-750,1,63,150,13),REED,.99,118,True)
    d.lock(-748,55)
    d.lock(-748,-55)
    d.docket(-747,0,'TOP',.84,True)
    d.box(-622,0,135,9,CLAY)
    d.code('01',-556,0,74,49,SILT,angle=90,font='bahnschrift.ttf',split=True)
    d.seam([(-665,-152),(-642,-120),(-602,-112),(-458,-17)])
    d.studline((-693,159),(-693,-159),68)
    # The former panel's short edges led into a latch now underneath the
    # forward ventilator. Do not clip the lid in half on the installed deck.
    if not carrier:
        d.stroke([(144,-20),(361,-20),(385,-37),(534,-37)],SILT,4)
        d.seam([(133,32),(343,32),(363,52),(463,52),(495,84),(592,84)])
        d.code('K-01',257,12,131,45,SLATE)
        d.lid(clipper(423,4,76,51,7),SILT,.99,123,True)
        d.tie(423,4,9)
        d.stripe(519,54,4,r=1.19)
        d.seam([(509,-119),(486,-99),(483,-37)])
        d.studline((205,-68),(374,-68),40)
    d.seam([(-1082,0),(-1032,0)],scale=.8)

def tail(d):
    # Recessed structural centre, not an extra panel in front of the flush locks.
    d.lid(clipper(0,150,378,159,19),SLATE,.96,123,False)
    d.poly([(-186,206),(-168,224),(-156,224),(-156,81),(-175,81),(-186,93)],EDGE,133)
    d.poly([(186,206),(168,224),(156,224),(156,81),(175,81),(186,93)],EDGE,133)
    d.box(0,152,280,69,GRIP,108,9)
    d.seam([(-137,111),(-119,94),(120,94),(137,111)],hard=True)
    d.seam([(-137,199),(-119,214),(120,214),(137,199)],hard=True)
    d.code('K-01',-48,153,124,43,BONE,font='bahnschrift.ttf')
    d.code('24 U',72,161,49,16,SILT)
    d.box(74,141,74,8,GOLD)
    for s in (-1,1):
        d.studline((143*s,207),(143*s,91),37,1.73)
        d.stripe(s*186,46,4,r=1.04)
        d.tie(235*s,169,8.4)
        d.box(219*s,58,12,34,SLATE,101)
        d.docket(s*238,234,'BOND',.94)
        d.docket(s*129,296,'HOT',.9,True)
        for j in range(4):
            d.stroke([(s*(278+3*j),242+j*6),(s*352,280+j*4)],IRON,2.6,142)
    d.stroke([(-102,286),(102,286)],CLAY,9)
    d.code('KEEP  CLEAR',0,72,78,8,SILT)

def fore(d):
    d.lid([(-87,27),(-74,43),(74,43),(87,27),(73,-17),(-73,-17)],EDGE,.96,115)
    d.code('K-01',0,15,57,17,BONE)
    d.box(0,0,78,4,GOLD)
    for s in (-1,1):
        d.tie(61*s,15,6.2)
        d.seam([(125*s,22),(163*s,39),(182*s,63),(226*s,85)])
        d.studline((95*s,57),(196*s,99),39,1.83)
        d.docket(211*s,90,'TOW',1.1)
        d.stripe(168*s,19,3,r=.86)
        d.stroke([(382*s,8),(451*s,16),(564*s,16)],REED,9)
        d.stripe(529*s,83,3,r=1.14)

def belly(d):
    d.box(-200,0,2500,1360,INK)
    for s in (-1,1):
        for x in [-987,-769,-553,-340,340,550,756]:
            d.lid(clipper(x,207*s,190,158,19),SLATE,1.4,132,True)
            d.stripe(x-56,154*s,4,r=1.1)
            d.lock(x,254*s)
        for y in (358,460,558):
            d.seam([(-1107,s*y),(-947,s*y),(-678,s*(y-105)),(-597,s*(y-149))],scale=2.,hard=True)
        d.stroke([(-608,s*301),(-441,s*301)],EDGE,28,88)
    d.lid(clipper(-437,0,560,182,25),GRIP,1.77,143,True)
    d.studline((-639,0),(-245,0),38,3)
    d.code('K-01',432,0,157,59,CLAY)
    d.stripe(611,0,5,r=1.55)

def field(shape,scale,rng,stretch=1):
    h,w=shape
    a=rng.standard_normal((max(3,round(h/(scale*stretch))),max(3,round(w/scale))),dtype='f')
    return np.array(Image.fromarray(a).resize((w,h),Image.Resampling.BILINEAR))
def dilate(a,r=3):
    return np.array(Image.fromarray(a.astype('uint8')).filter(ImageFilter.MaxFilter(r)))
def spread(a,r=3):
    return np.array(Image.fromarray(a.astype('uint8')).filter(ImageFilter.GaussianBlur(r)),dtype='f')/255
def border(a):
    edge=np.zeros(a.shape,bool)
    for ax in [0,1]:
        for off in [-1,1]:
            edge|=np.roll(a,off,ax)!=a
    return edge
def tone(part,ids,view):
    paint=np.array(COATS,dtype=np.uint8)[ids].copy()
    paint[(part>=3)&(ids==1)]=REED
    paint[(part>=3)&(ids==2)]=SAGE
    if view==0:
        paint[(ids==3)]=SILT
        paint[(part>=3)&(ids==21)]=IVORY
    if view in (1,2):
        paint[(part>=3)&(ids==21)]=CLAY
    return paint

def panel(ch,j,*,tiles=TILES,plan=PLAN,illustrate=None,pressed=False):
    ratio=tiles[j][2]
    shape=ch.shape; h,w=shape
    rng=np.random.default_rng(2972+j)
    ids=ch['slot']
    depth=ch['depth']
    samples=5 if pressed else 2
    f=Skin(shape,j,samples*ratio,samples)
    f.x,f.y=plan[j][4:6]
    if illustrate is None:(dorsal,flank,flank,fore,tail,belly)[j](f)
    else:illustrate(f)
    # RGBA here is DATA, unpremultiply is invalid, so filter channel by channel.
    sampling=Image.Resampling.BOX if pressed else Image.Resampling.LANCZOS
    if pressed:
        # Brush index is a data channel, not opacity. Decode area coverage
        # separately. When it is treated as straight RGB, the transparent
        # part of a subpixel seam injects black dots and bare-metal flakes.
        coverage=f.finish.getchannel('A').point([0]+[255]*255)
        cover=np.asarray(coverage.resize((w,h),sampling),dtype='f')/255.
        del coverage
    finish=np.stack([np.asarray(f.finish.getchannel(k).resize((w,h),sampling)) for k in range(4)],axis=-1)
    ht=np.array(f.h.resize((w,h),sampling),dtype='f')
    del f
    confidence=ids>0
    steel=np.isin(ids,(10,11,13,15,17,19,20,22,23,24))
    hit=(finish[:,:,3]>23)&~steel
    raw=tone(ch['piece'],ids,j)
    if pressed:
        # On Kestrel the inboard ramp and outboard case are cast to the same
        # paint schedule. Do not colour the moving black seals or bare latches.
        raw[np.isin(ids,(7,18))]=(144,155,143,149)
        if j in (1,2):raw[(ids==21)&(ch['piece']>=3)]=(150,158,143,158)
    soft=(finish[:,:,3]<61)&(np.max(finish[:,:,:3],axis=2)<51)&(ht>108)
    hit&=~soft
    # Discard accidental projection onto deep hangar returns or a remote skin.
    if j in (1,2):hit&=(depth>200)
    if j in (3,4):hit&=(depth>594)
    if j==0:hit&=(depth>10)
    if illustrate is not None:hit&=~np.isin(ids,(9,10,11,17,19))
    if pressed:
        hit=(cover>.008)&~steel&~np.isin(ids,(9,10,11,17,19))
        if j in (1,2):hit&=depth>200
        if j in (3,4):hit&=depth>594
        if j==0:hit&=depth>10
        raw[hit]=np.rint(finish[hit]+raw[hit].astype('f')*(1.-cover[hit,None])).clip(0,255)
    else:raw[hit]=finish[hit]
    ht[~hit]=128
    # Darken contact lines and grime traps. The same stroke does not cross
    # a material break onto a real vent or into the boarding doorway.
    joins=border(ids)|((ht<106)&(np.abs(ht-np.roll(ht,1,axis=1))>5))
    edge=np.zeros(shape,np.float32)
    for ax in (0,1):
        d0=depth-np.roll(depth,1,ax)
        d1=depth-np.roll(depth,-1,ax)
        step=(np.abs(d0+d1)>1)&(np.maximum(abs(d0),abs(d1))<60)
        joins|=step
        edge+=step*np.clip((d0+d1)*.17,-1,1)
    occ=ch['ao'].astype('f')/255
    inside=spread(255.*joins,1.9*ratio)
    strain=np.maximum(np.abs(ht-np.roll(ht,1,axis=0)),np.abs(ht-np.roll(ht,1,axis=1)))
    line=joins+np.minimum(1,strain/23)
    valley=spread(np.clip(255*(line+np.maximum(0,-edge)),0,255),4*ratio)
    coast=spread(np.clip(216*(line+edge),0,255),1.24*ratio)
    base=raw[:,:,:3].astype('f')
    gloss=raw[:,:,3].astype('f')
    wave=field(shape,57*ratio,rng)
    touch=field(shape,5.3*ratio,rng)
    wear=field(shape,1.49*ratio,rng)
    sand=rng.standard_normal(shape,dtype='f')
    edd=(np.clip(.62*wave+.31*touch,.0,1)+.58)
    # Small chips, dragged heel marks by footholds, patchwork repaint.
    scratch=coast*np.maximum(wear*.35+sand*.24+touch*.29+wave*.28+.33,0)
    chip=np.clip((scratch-.245)*2.55,0,.84)
    if pressed:
        # Chips belong at the edges of actual working metal, not on every
        # sampled depth jump across a bevel. Restrict to scattered contact patches.
        abrasive=np.clip((touch+.42*wave-1.35)*.9,0,1)
        chip*=abrasive*.36
    chip[steel]*=.33
    swipe=field(shape,2.75*ratio,rng,8 if 0<j<5 else .43)
    scuff=field(shape,28*ratio,rng,.138 if j==0 else 2.85)
    puddle=valley*edd*.39
    runoff=np.roll(inside,round(4*ratio),axis=0)
    for i in range(2,14):
        runoff+=np.roll(inside,round(i*3*ratio),axis=0)*(1-i/14)
    runoff=np.minimum(.8,runoff*.63)*np.maximum(0,swipe+.52*touch+wave-.15)
    oxide=(puddle+.036*runoff+.08*inside)*(1-.47*chip)
    shade=(1.-.66*(1.-np.sqrt(occ))-.28*(1.-occ))*(1-.32*inside-.55*puddle)
    shade+=.018*wave+.011*touch+.014*scuff+.008*sand+.011*wear-.021*runoff+.076*coast
    if pressed:
        # Preserve occlusion from measured depth. A turned face is continuous
        # paint; projecting a high-contrast pair of lines here doubled the bevel.
        shade=(1.-.64*(1.-np.sqrt(occ))-.30*(1.-occ))*(1.-.17*inside-.32*puddle)
        shade+=.012*wave+.006*touch+.008*scuff+.004*wear-.012*runoff+.012*coast
        oxide*=.48
    shade=np.clip(shade,.31,1.19)
    base*=shade[...,None]
    base-=oxide[:,:,None]*np.array([26.,40.,47.],dtype='f')
    col=np.where(base[:,:,0]<144,200.,117.)
    for k,r in enumerate((1.,1.05,1.07)):
        base[:,:,k]=base[:,:,k]*(1.-chip)+col*r*chip
    gloss+=8.5*wave+7.2*swipe+6.1*wear+6.2*sand+13.*valley+10.8*scuff
    if pressed:
        gloss=raw[:,:,3].astype('f')+6.1*wave+3.9*swipe+2.4*wear+1.9*sand+5.6*valley+7.2*scuff
    gloss=np.maximum(np.where(raw[:,:,3]>70,82.,22.),gloss)
    gloss=gloss*(1.-chip)+41*chip
    # Millimetre-height return and softened shoulder of a pressed seam.
    bump=Image.fromarray(np.clip(ht-6*chip+1.25*wear+.87*sand,0,255).astype('u1'))
    if pressed:
        bump=Image.fromarray(np.clip(ht-3*chip+.19*wear+.14*sand,0,255).astype('u1'))
    soft=np.array(bump.filter(ImageFilter.GaussianBlur(.76*ratio)),dtype='f')
    ny,nx=np.gradient(soft)
    data=np.stack((128-nx*ratio*3.55,128-ny*ratio*3.55,
                   (depth+64)*.192,255.*confidence),axis=2)
    skin=np.dstack((base,gloss))
    skin=skin.clip(0,255).astype('uint8')
    data=data.clip(0,255).astype('uint8')
    # Colour bleed through the mip footprint at silhouettes.
    if j in (1,2):confidence&=(depth>121)
    if j in (3,4):confidence&=(depth>244)
    if j==0:confidence&=(depth>41)
    data[:,:,3]=np.where(confidence,255,0)
    for _ in range(8):
        orig=confidence.copy()
        for k in (0,1):
            for sign in [-1,1]:
                mask=(~confidence)&np.roll(orig,sign,axis=k)
                a,b=np.where(mask)
                u,v=(a-sign,b) if k==0 else (a,b-sign)
                u=u%h;v=v%w
                if len(a):
                    skin[a,b]=skin[u,v]
                    data[a,b,:3]=data[u,v,:3]
                    confidence[a,b]=True
    return skin,data
def print_run(folder=None):
    outside=Image.new('RGBA',(4096,4096),IVORY)
    normal=Image.new('RGBA',(4096,4096),(128,128,0,0))
    for views in ((1,2),(0,),(3,4),(5,)):
        data,names=scans(TILES[views[0]][2],True,views)
        assert names==TAGS
        for i,ch in zip(views,data):
            k,l=panel(ch,i)
            u,v,a=TILES[i];h,w=ch.shape
            assert u+w<=4096 and v+h<=4096
            outside.paste(Image.fromarray(k),(u,v))
            normal.paste(Image.fromarray(l),(u,v))
    if folder:
        outside.save(folder/'T_Carrier.png',compress_level=2)
        normal.save(folder/'T_Stamp.png',compress_level=2)
        surfgrain(folder)
        return
    return outside,normal

def surfgrain(folder):
    shape=(512,512)
    rng=np.random.default_rng(8801)
    # Periodic shot-peen brushed normal; 86 cm sample, 1.7 mm per texel.
    h=rng.standard_normal(shape,dtype='f')
    a=.72*h+.14*(np.roll(h,1,0)+np.roll(h,-1,0))
    m=(np.roll(a,2,1)+np.roll(a,-2,1))*.5+.27*h
    s=np.stack([128+63*a,128+52*(np.roll(m,1,0)-np.roll(m,-1,0)),
                128+49*(np.roll(m,1,1)-np.roll(m,-1,1))],2)
    Image.fromarray(s.clip(0,255).astype('u1')).save(folder/'T_Enamel.png')

def press_proof():
    outside,extra=print_run()
    im=outside.convert('RGB')
    b=Image.new('RGB',im.size,'#14181D')
    b.paste(im,(0,0),extra.getchannel('A'))
    b=b.resize((1480,1480),Image.Resampling.LANCZOS)
    buf=io.BytesIO()
    b.save(buf,format='JPEG',quality=94)
    print(base64.b64encode(buf.getvalue()).decode())
if __name__=='__main__':press_proof()

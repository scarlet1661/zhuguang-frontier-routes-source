"""Haven, diptych in vitrified transfer. All sizes in the print's 1000-unit
grid. Kiln colours are authored in sRGB. UV and roughness belong to the wipe
panel; all the marks (including the signed keel) belong under the clear glaze.
Rerun directly for the approved variant, or proof 1/2/3 to compare inks.
"""
import math,sys,random,base64,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps,ImageFilter,ImageFont
from math import pi,sin,cos,sqrt
from isolate import OUT
import port_profiles
def color(h):
    if isinstance(h,str):return tuple(bytes.fromhex(h.strip('#')))
    return tuple(h)
def table(stops):
    p,c=zip(*stops)
    return np.clip(np.stack([np.interp(np.linspace(0,1,1024),p,v)for v in zip(*map(color,c))],axis=-1),0,255).round().astype('uint8')
def mapink(y,tab):
    return table(tab)[np.clip(np.rint(y*1023),0,1023).astype('uint16')]
def uneven(rng,w,h,q,p=None):
    if p is None:p=q
    field=Image.fromarray(rng.standard_normal((max(2,int(h/p)),max(2,int(w/q))),dtype=np.float32))
    return np.asarray(field.resize((w,h),Image.Resampling.BICUBIC))
def pull(print_name):
    p=OUT/'profiles96'/(print_name+'.png')
    return np.asarray(Image.open(p).convert('RGB'))
def proof_body(arr,swatch,thresholds=False):
    # Contact shadows and incident direction come from the same generated hull.
    y=(arr[:,:,0]*.3+arr[:,:,1]*.61+arr[:,:,2]*.09).astype('float32')/255.
    mask=np.max(arr,axis=-1)>0
    if thresholds:
        y=(np.digitize(y,[.105,.168,.24,.33,.404,.511,.695,.83])*.12+.044*y)
    value=mapink(y,swatch)
    if thresholds:
        # Screen-printed safety enamel, reserved for the light of the arms.
        value[(arr[:,:,0].astype('int16')>arr[:,:,1]*1.34)&(y>.12)]=color('d95224')
    tile=Image.fromarray(value)
    tile.putalpha(Image.fromarray(mask.astype('u1')*255))
    return tile

class Ink:
    def __init__(self,im,w):
        self.im=im;self.scale=im.width/w
        self.draw=ImageDraw.Draw(im)
    def pt(self,x,y):return round(x*self.scale),round(y*self.scale)
    def poly(self,pts,c):self.draw.polygon([self.pt(x,y)for x,y in pts],color(c))
    def line(self,pts,c,r=1.):
        self.draw.line([self.pt(x,y)for x,y in pts],color(c),max(1,round(r*self.scale)),joint='curve')
    def oval(self,x,y,r,c,ry=None):
        if ry is None:ry=r
        self.draw.ellipse((*self.pt(x-r,y-ry),*self.pt(x+r,y+ry)),color(c))
    def path(self,pts,c,r=.7):
        self.line([cubic(i*.005,*pts) for i in range(201)],c,r)
    def text(self,at,size,s,c,font='Dengb.ttf',anchor='mm'):
        f=ImageFont.truetype('C:/Windows/Fonts/'+font,round(size*self.scale))
        self.draw.text(self.pt(*at),s,fill=color(c),font=f,anchor=anchor)
def cubic(t,a,b,c,d):
    return tuple((1-t)**3*x+3*t*(1-t)**2*y+3*t*t*(1-t)*q+t**3*v for x,y,q,v in zip(a,b,c,d))

def flecks(ink,seed,amount,high=570):
    rng=random.Random(seed)
    for n in range(amount):
        x=rng.uniform(28,972);y=rng.uniform(20,high)
        r=1.73*(rng.random()**4)+.23
        c=rng.choice(['e6d8b5','7aa6ae','699497','fce9b5'])
        ink.oval(x,y,r,c)
        if n%59==0:
            ink.poly([(x-6,y),(x-1,y-1),(x,y-10),(x+1,y-1),(x+6,y),(x+1,y+1),(x,y+10),(x-1,y+1)],'f8e9cd')

def falcon(ink,cx,cy,span,theta,small=False):
    # Quartering away from the transfer limb. Short nose, two round wells,
    # cropped horizontal shutters, dipping guard and a central freight lock.
    def v(u,w):
        x=u*span/300.;y=w*span/300.
        return cx+cos(theta)*x-sin(theta)*y,cy+sin(theta)*x+cos(theta)*y
    def p(c,*args):ink.poly([v(x,y)for x,y in args],c)
    def l(c,r,*args):ink.line([v(x,y)for x,y in args],c,r*span/300.)
    def ring(x,y,a,b,c):
        ink.poly([v(x+a*sin(2*pi*j/44),y+b*cos(2*pi*j/44)) for j in range(44)],c)
    dark='102b36';shade='224955';hull='829c96';lit='f7e5b5';fire='ea582d';mid='ebb46a'
    if small:
        p(dark,(-81,7),(-62,-24),(-17,-33),(58,-32),(148,-1),(155,14),(99,38),(-59,38))
        p(lit,(-81,7),(-62,-24),(25,-32),(148,-1),(27,-14),(-74,12));return
    # Slanting plated fuselage. End caps are seen against the haze from below.
    p(dark,(-118,-23),(-91,-57),(5,-82),(123,-75),(174,-44),(180,-22),(94,36),(-63,58),(-106,39))
    p(shade,(-34,6),(173,-47),(177,-22),(67,42),(-35,56))
    p(hull,(21,4),(150,-43),(171,-32),(124,5),(41,34))
    p(lit,(-79,-48),(4,-82),(122,-74),(170,-46),(113,-49),(-44,-19))
    p(hull,(-79,-48),(-13,-59),(92,-65),(121,-53),(-15,-26))
    p(shade,(6,-13),(21,-40),(108,-55),(134,-47),(52,-11))
    p(fire,(53,-20),(94,-37),(133,-43),(139,-34),(60,-4))
    p(dark,(60,-27),(65,-40),(119,-52),(121,-41))
    for j in range(6):
        u=65+j*8.2
        l(hull,1.6,(u,-26-j*2.2),(u+3.3,-39-j*2.1))
    p('507376',(-70,-56),(-52,-68),(39,-84),(92,-81),(101,-70),(-14,-42))
    p(lit,(-70,-56),(-52,-68),(39,-84),(91,-81),(12,-79))
    p('123744',(110,-72),(123,-74),(159,-53),(129,-54))
    l(fire,4,(100,-6),(164,-33))
    p(shade,(-127,-26),(-98,-55),(-17,-47),(17,-29),(20,24),(4,39),(-99,53),(-125,31))
    p(dark,(-89,-24),(-32,-29),(-20,-23),(-14,19),(-27,32),(-91,36),(-103,30))
    l(lit,3,(-106,16),(-103,-26),(-41,-29),(-28,-21))
    for i,(x,y,r) in enumerate([(-141,12,40),(0,12,48)]):
        p(dark,(x-r*.91,y-r*.76),(x+r*.14,y-r*1.33),(x+r*1.15,y-r*1.51),(x+r*1.54,y-r*.90),(x+r*1.27,y+r*.47),(x+r*.61,y+r*.93),(x-r*.88,y+r*.68))
        ring(x+10,y-3,r*1.,r*1.08,'4d7375')
        ring(x+5,y,r*.99,r,mid)
        ring(x,y,r*.97,r,dark)
        ring(x-6,y+1,r*.77,r*.83,'254d58')
        ring(x-9,y+1,r*.61,r*.702,'4ba7b4')
        ring(x-10,y+1,r*.46,r*.556,'f9e7c4')
        ring(x-9,y+1,r*.286,r*.328,'fefff1')
        p(lit,(x-r*1.1,y-r*.51),(x-r*.42,y-r*1.24),(x+r*.54,y-r*1.41),(x+r*1.28,y-r*1.67),(x+r*1.63,y-r*1.24),(x+r*.47,y-r*1.05),(x-r*.43,y-r*.97))
        p(fire,(x+r*.48,y-r*1.05),(x+r*1.63,y-r*1.24),(x+r*1.4,y-r*.92),(x+r*.39,y-r*.74))
    p('143947',(-102,-23),(-52,-25),(-49,29),(-98,33))
    l(lit,3,(-101,31),(-98,-19),(-52,-23),(-47,26),(-101,31))
    l(mid,1.84,(-89,2),(-82,2));l(mid,1.84,(-66,1),(-59,1))
    p('9dab94',(-115,-43),(-100,-53),(-48,-54),(-37,-33),(-96,-28))
    l('fff6cd',1.8,(-25,-51),(15,-62),(75,-69))
    for i in range(4):l(lit,2,(39+i*12,-52-i*2.4),(44+i*12,-53-i*2.4))

GLAZES=[
    ['103e4c','33838a','85bbbb','f1d89d','f1d79a','e69851','eb5331','e67138','f2cf8c'],
    ['172d45','27546c','437996','cc8963','f0ad73','eda666','efbd69','f4cc8d','ffefba'],
    ['294952','548586','89a496','ded9b9','dedabd','c9c8a6','ca4923','df6028','f1a854']]
def porcelain(variant=0,side=1680):
    ink=GLAZES[variant]
    w=side;h=round(side*1.165)
    y,x=np.ogrid[0:h,0:w]
    x=x.astype('f')*1000/w;y=y.astype('f')*1000/w
    rng=np.random.default_rng(6514);spr=random.Random(8422)
    # Granulation breaks up fields of equal ink, but is not a baked highlight.
    marbling=uneven(rng,w,h,w*.144)*.014+uneven(rng,w,h,w*.086)*.004
    ridge=2104.-np.sqrt(((x-61.)/1.02)**2+(y-2815.)**2)
    day=np.clip((712+ridge*.84+x*.008)/1050+marbling,0,1)
    redial=np.hypot(x-725,y-302)/228.
    sky=mapink(day,[(0,ink[0]),(.275,ink[1]),(.452,ink[2]),(.602,ink[3]),(.67,ink[4]),(1,ink[5])])
    disc=mapink(np.clip((y-74)/447+marbling*.25,0,1),[(0,ink[6]),(.66,ink[7]),(1,ink[8])])
    # Slip stencil, dry brush falloff, high-altitude bands at the limb.
    sky=np.where((redial+marbling*.017<1.)[...,None],disc,sky)
    scene=Image.fromarray(sky)
    art=Ink(scene,1000)
    flecks(art,13,220,318)
    for j in range(22):
        t=spr.uniform(0,1)
        k=np.linspace(0,2*pi,130)
        rx=232.+spr.random()*9
        a=spr.random()*pi
        pts=[(725+rx*cos(a+u),302+rx*sin(a+u)) for u in k[:spr.randint(2,26)]]
        art.line(pts,'f7d584',.65)
    for j in range(15):
        x0=spr.uniform(0,930);y0=spr.uniform(173,493);s=spr.uniform(113,312)
        if y0<272 and x0<543:continue
        art.line([(x0,y0),(x0+s,y0-s*.088)],'fce4ab',spr.uniform(.6,2.7))
        if j%2:art.line([(x0+s*.6,y0+2),(x0+s*.93,y0+2-s*.026)],'f9d796',.61)
    # The dry atmosphere is suspended around a curved earth, not a horizon stripe.
    for j in range(4):
        pts=[(k,2815.-sqrt(2118.**2-((k-61.)/1.02)**2)-7.*j)for k in range(-2,1007,4)]
        art.line(pts,'ffe8b9',j+1.)
    # Sailing line, sail training tenders and the beacons of the high arc.
    route=[(-5,687),(251,72),(774,-141),(1093,323)]
    art.path(route,'edd5a0',1.52)
    art.path([(-37,701),(242,55),(792,-146),(1105,319)],'e8c589',.49)
    for k in (17,58,83,106,140,167):
        u,v=cubic(k/200,*route)
        art.oval(u,v,3.21 if k!=58 else 6.1,'f5eba7')
    # Two-layer transfer, dark oil blue traps and knockouts into fired buff.
    ship=proof_body(pull('haven'),[(0,'0b2834'),(.24,'143945'),(.39,'265764'),(.53,'41747b'),
        (.64,'e59f63'),(.784,'efc680'),(.96,'fff5c5')],True)
    ship=ship.rotate(-6,resample=Image.Resampling.BICUBIC,expand=True)
    ship=ship.crop(ship.getbbox())
    ship=ship.resize((round(w*.745),round(w*.745*ship.height/ship.width)),Image.Resampling.LANCZOS)
    at=art.pt(92,149)
    scene.paste(ship,at,ship)
    for u,v,sz in [(886,553,46),(902,572,23),(738,610,36)]:
        art.line([(u-76,v+45),(u,v)],'ffecb6',1.86)
        falcon(art,u,v,sz,-.47,True)
    # Winds and surf seen obliquely through a continental cloud belt. Quantise
    # paint into broad coats, with scalloped intrusions rather than uniform noise.
    paper=np.asarray(scene).copy()
    weather=np.zeros_like(marbling)
    for period,weight in [(285,.44),(114,.243),(54,.178),(23,.126),(9,.077),(4.4,.051),(2,.019)]:
        weather+=uneven(rng,w,h,period*w/1000,period*w*.00044)*weight
    streak=uneven(rng,w,h,w*.14,w*.0043)
    fog=weather+.13*streak+.18*np.sin(ridge*.03+x*.006)
    water=[(0,'edb766'),(.055,'e58644'),(.103,'c15537'),(.24,'508891'),(.36,'30616d'),(.64,'103f4e'),(1,'142f40')]
    if variant==1:water=[(0,'fdefaf'),(.064,'ddb27d'),(.133,'9e5661'),(.18,'884757'),(.36,'4a4862'),(.82,'172e45'),(1,'182d43')]
    if variant==2:water=[(0,'e5b062'),(.07,'da5c34'),(.15,'ba4824'),(.24,'679489'),(.67,'255057'),(1,'152f35')]
    planet=mapink(np.clip(ridge/578.+.095*fog,0,1),water)
    fleeces=mapink(np.clip(ridge/701.+.08*fog,0,1),[(0,'fff6d1'),(.19,'fcecba'),(.27,'f4b266'),(.35,'bca386'),(.536,'609596'),(1,'194356')])
    diffuse=1.-np.clip((ridge+4)/580,0,.87)
    clouds=np.clip((fog-.16+diffuse*.29)*6.,0,1)
    mix=(np.rint(clouds*3)/3.)[...,None]
    over=(np.where((ridge>-3.)[...,None],planet*(1-mix)+fleeces*mix,np.array(color('f6e0aa')))).astype('u1')
    paper=np.where((ridge>-8.)[...,None],over,paper)
    scene=Image.fromarray(paper)
    art=Ink(scene,1000)
    # Traces are offset in depth and start behind the engine centres.
    for x0,y0,sgn in [(311,916,1),(443,865,-1)]:
        wake=[(-164.,1212.),(201.,947.),(303.,y0+83.),(x0,y0)]
        wake[0]=(-18. if sgn==-1 else -177.,1333. if sgn==-1 else 1230.)
        wake[1]=(176.,1096. if sgn==-1 else 1012.)
        wake[2]=(x0-116,y0+50)
        for offset,b,c in [(0,17.,'abe3cf'),(-3.6,4.7,'fff4ba'),(6.4,4.6,'f3e9c7'),(17.1,1.61,'97c5af')]:
            art.path([(x,y+offset)for x,y in wake],c,b)
    falcon(art,460,845,305.,-.324)
    # Press mark: a bird folded out of the horizon, in an enamel cartouche.
    art.poly([(867,980),(940,980),(940,1102),(867,1102)],'c8522c')
    art.line([(873,986),(934,986),(934,1096),(873,1096),(873,986)],'f8d999',1.72)
    for i,g in enumerate('启明'):
        art.text((904,1013+i*51),47,g,'ffe6a6','STFANGSO.TTF')
    art.line([(801,1102),(860,1102)],'efd893',.92)
    # A little laminate ageing in dull mid-tones. No occlusion is painted in.
    arr=np.asarray(scene,dtype='f')
    grain=uneven(rng,w,h,2.3)*4.13+uneven(rng,w,h,5.2)*1.73+rng.standard_normal((h,w),dtype='f')*3.29+marbling*113.
    grain+=.86*np.sin(.747*x+.117*y)*np.cos(.233*x-.84*y)
    return Image.fromarray(np.clip(arr+grain[...,None],0,255).astype('u1'))

if __name__=='__main__':
    frames=[porcelain(i,1030)for i in range(3)]
    proof=Image.new('RGB',(1200,466))
    for j,f in enumerate(frames):proof.paste(f.resize((400,466),Image.Resampling.LANCZOS),(400*j,0))
    a=io.BytesIO()
    proof.save(a,format='JPEG',quality=94)
    print(base64.b64encode(a.getvalue()).decode('ascii'))

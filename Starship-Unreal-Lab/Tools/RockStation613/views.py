"""Draw design views of the actual blockout and the existing mining equipment."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from greybox import LAB, OUT, mesh, load, STATIONS

sys.path.insert(0,str(LAB/'Tools/Rock568'))
import mesh_delta

ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
FONT='C:/Windows/Fonts/msyh.ttc'
BOLD='C:/Windows/Fonts/msyhbd.ttc'
def text(d,xy,s,size=22,colour='#eef2ed',bold=False):
    d.text(xy,s,font=ImageFont.truetype(BOLD if bold else FONT,size),fill=colour)

def equipment():
    roots=[ART/'ART-WORLD-14-belt-environment-v1/candidate-pad-supports-p0-r1',
           ART/'ART-WORLD-11-belt-mine-worksite-v1/candidate-ore-bin-roof-p0',
           ART/'ART-WORLD-11-belt-mine-worksite-v1/candidate-main-p0',
           ART/'ART-WORLD-04-outer-belt-v1/staging-p0']
    pieces=[]
    for row in load(LAB/'Content/World428/Data/assembly.json')['pieces']:
        if row['id'] not in {'belt_mine/%03d'%i for i in [0,1,2,3,4,8,9,10,11,12]} and '/pad577/base' not in row['id']:continue
        name=row['asset'].split('/')[-1]+'.fbx'
        source=next(root/'fbx'/name for root in roots if (root/'fbx'/name).exists())
        doc=mesh_delta.k.read(source)
        geo=next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
        value=lambda node,key:mesh_delta.k.value(node.one(key).props[0])
        verts=value(geo,'Vertices').reshape(-1,3)
        ix=value(geo,'PolygonVertexIndex')
        assert np.all(ix[2::3]<0) and len(ix)%3==0
        tris=verts[np.where(ix<0,-ix-1,ix).reshape(-1,3)]
        slots=value(geo.one('LayerElementMaterial'),'Materials')
        if len(slots)==1:slots=np.full(len(tris),slots[0])
        basis=np.array([row[a+'AxisUe'] for a in 'xyz'])
        tr=(tris[...,[1,0,2]]@basis*row['scale']+row['locationUeCm'])/100
        base=([162,138,92] if name.endswith(('Gantry.fbx','OreBin.fbx','Derrick.fbx')) else
              [107,103,95] if 'CutFace' in name else [100,129,131])
        cols=np.tile(base,(len(tr),1))
        cols[slots==1]=(79,80,76)
        pieces.append((row['id'],tr,cols))
    # Exact footprint and top of the installed berth.
    p=np.array([[-70,-60,-1.65],[70,-60,-1.65],[70,60,-1.65],[-70,60,-1.65]])
    pieces.append(('berth',p[[[0,1,2],[0,2,3]]],np.tile([80,153,154],(2,1))))
    return pieces

def unit(v):return v/np.linalg.norm(v)

def perspective(pieces):
    _,v,f,g=mesh()
    colour={'exterior':(138,128,115),'lip':(154,137,114),'roof':(102,96,88),
            'floor':(119,119,111),'cutwall':(127,112,96),'adit':(84,79,66),'workingface':(160,108,68)}
    tr=np.concatenate([v[f]]+[t for _,t,c in pieces])
    albedo=np.concatenate([np.asarray([colour[tag] for tag in g])]+[c for _,t,c in pieces])
    w,h=1400,720
    eye=np.array([1220.,-245.,165.]);forward=unit(np.array([20.,0.,-20.])-eye)
    right=unit(np.cross(forward,[0,0,1]));up=np.cross(right,forward)
    cam=(tr-eye)@np.stack((right,up,forward)).T
    xy=cam[:,:,:2]/cam[:,:,2:]*np.array([1240,-1240])+[w/2,h/2+5]
    buf=np.full((h,w),np.inf)
    rgb=np.full((h,w,3),(17,24,32),dtype='uint8')
    normal=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
    normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-12)
    normal[(normal*(eye-tr.mean(1))).sum(1)<0]*=-1
    sun=unit(np.array([.82,-.22,.51]))
    # Artist's diagram light. None of these colours estimate game exposure.
    intensity=.44+.59*np.maximum(0,normal@sun)+.09*np.maximum(0,normal[:,2])
    colors=np.clip(albedo*intensity[:,None],0,255).astype('uint8')
    for screen,points,c in zip(xy,cam,colors):
        lo=np.maximum(0,np.floor(screen.min(0)).astype(int));hi=np.minimum([w,h],np.ceil(screen.max(0)).astype(int)+1)
        if np.any(hi<=lo):continue
        a,b,c2=screen;p=b-a;q=c2-a
        det=p[0]*q[1]-p[1]*q[0]
        if abs(det)<1.e-8:continue
        yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
        x=xx+.5-a[0];y=yy+.5-a[1]
        u=(x*q[1]-y*q[0])/det;z=(p[0]*y-p[1]*x)/det
        inside=(u>=0)&(z>=0)&(u+z<=1)
        if not inside.any():continue
        d=(1-u-z)/points[0,2]+u/points[1,2]+z/points[2,2]
        depths=np.divide(1,d,out=np.full_like(d,np.inf),where=d>0)
        local=buf[lo[1]:hi[1],lo[0]:hi[0]]
        m=inside&(depths<local);local[m]=depths[m]
        rgb[lo[1]:hi[1],lo[0]:hi[0]][m]=c
    im=Image.fromarray(rgb);d=ImageDraw.Draw(im)
    text(d,(38,25),'砾环采掘点   /   岩腹矿站',33,bold=True)
    text(d,(40,77),'朝主矿口回望  ·  CPU 体量草模',19,'#b4c2c9')
    text(d,(38,665),'洞口两翼前伸，岩顶向内后退。洞内青色为现有泊位，赭色为装卸设备。',20,'#cad4d2')
    im.save(OUT/'mine-mouth-concept.png')

def section(pieces):
    rings,*_=mesh();inner,outer=rings[list(STATIONS).index(0),:,:,1:]
    inner=np.vstack([inner[:2], [[-62,-5.3],[-47,-5.3],[-44,-6.2]],inner[2],[[44,-6.2],[47,-5.3],[62,-5.3]],inner[3:]])
    im=Image.new('RGB',(1400,890),'#101a21');d=ImageDraw.Draw(im)
    text(d,(42,28),'穿过泊位的横剖面',36,bold=True)
    text(d,(44,87),'站点中心 X = 0 m   /   岩体为拟建剖面，设备按现装坐标沿航线方向投影',21,'#b0c2c2')
    def pix(y,z):return int(678+y*1.32),int(490-z*1.32)
    d.polygon([pix(y,z) for y,z in outer],fill='#695e50',outline='#bca688',width=3)
    d.polygon([pix(y,z) for y,z in inner],fill='#1d3138',outline='#c0a98c',width=3)
    for id,t,col in pieces:
        if id=='berth':continue
        # Project the facility silhouettes onto this transverse section.
        for face,c in zip(t,col):
            d.polygon([pix(v[1],v[2]) for v in face],fill=tuple(map(int,c)))
    d.line([pix(-60,-1.65),pix(60,-1.65)],fill='#64d1c6',width=5)
    d.rectangle([pix(-45,35),pix(45,-5)],outline='#67c4bf',width=2)
    def pointer(pos,end,label):
        x,y=pos; X,Y=end
        d.line([(x,y+32),(x+16,y+48),(X,Y)],fill='#d0ccae',width=2)
        d.ellipse([X-3,Y-3,X+3,Y+3],fill='#f0ce87')
        text(d,(x,y),label,20,'#f5e8c7',True)
    pointer((252,382),pix(-90,23),'南侧储运 · 三座矿仓')
    pointer((513,308),pix(4,128),'天然岩顶')
    pointer((965,317),pix(128,64),'北侧采掘 · 破碎与转运')
    text(d,(730,551),'泊位宽 120 m',20,'#f5e8c7',True)
    d.line([pix(46,-1.65),(778,537),(819,537)],fill='#d0ccae',width=2)
    d.rectangle((32,833,1368,880),fill='#101a21')
    text(d,(45,846),'青框为飞行保护带横截面，宽 90 m。前后通廊沿图面垂直方向贯通。',20,'#bfd4d2')
    im.save(OUT/'berth-section.png')

def plan_view():
    _,v,f,g=mesh()
    im=Image.new('RGB',(1400,860),'#101a21');d=ImageDraw.Draw(im)
    text(d,(42,24),'矿站平面   /   从矿脉到货舱',34,bold=True)
    text(d,(44,76),'站点局部 Z = +12 m 水平剖切，+X 主进港方向在右',20,'#b8c9c8')
    def p(x,y):return (int(696+x*1.03),int(467-y*1.03))
    for face,tag in zip(v[f],g):
        cut=[]
        for a,b in zip(face,np.roll(face,-1,axis=0)):
            if (a[2]<12)!=(b[2]<12):cut.append(a+(b-a)*(12-a[2])/(b[2]-a[2]))
        if len(cut)==2:d.line([p(*q[:2]) for q in cut],fill='#dfae70' if tag in ('adit','workingface') else '#b3a188',width=4)
    # Original installed footprint projected down to the plan.
    for row in load(LAB/'Content/World428/Data/assembly.json')['pieces']:
        if row['id'] not in {'belt_mine/%03d'%i for i in (0,1,2,3,8,9,10,11,12)}:continue
        a,b=np.array(row['boundsUeCm'])/100
        d.rectangle([p(a[0],b[1]),p(b[0],a[1])], fill='#895e35' if row['id'][-3:] not in ('008','009') else None,outline='#ae9266')
    d.rectangle([p(-70,60),p(70,-60)],fill='#25565d',outline='#73c8c1',width=2)
    for x in range(-460,470,14):d.line([p(x,0),p(x+8,0)],fill='#7ebeb8',width=2)
    for x in (262,395):
        px,py=p(x,0);d.line([(px+8,py-5),(px,py),(px+8,py+5)],fill='#7ebeb8',width=2)
    text(d,(662,486),'泊位',19,'#dbf1eb',True)
    text(d,(1023,421),'主矿口',22,'#d5e5e4',True)
    text(d,(121,423),'背侧通廊',20,'#d5e5e4',True)
    def label(xy,target,s):
        x,y=xy;X,Y=p(*target);d.line([(x+12,y+29),(x+23,y+43),(X,Y)],fill='#c8ad83',width=2)
        text(d,xy,s,20,'#f4d9a7',True)
    label((800,208),(-16,218),'北壁盲采巷')
    label((387,279),(-8,111),'破碎与转运')
    label((862,584),(72,-90),'南台矿仓')
    d.rectangle((32,811,1368,855),fill='#101a21')
    text(d,(45,819),'细线为母岩外壁与洞壁；暖色为工业设施投影。采巷在岩内止于工作面。',20,'#bacbc9')
    im.save(OUT/'operating-plan.png')

if __name__=='__main__':
    data=equipment()
    perspective(data)
    section(data)
    plan_view()

"""Localize native inner-liner contacts in the frozen source triangles; CPU only."""
import math,sys,itertools
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel454';P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
scene=read(E/'scene.json');data=read(P/'data/m1.json');mechanisms=read(P/'data/mechanisms-p1.json')
def sub(a,b):return [x-y for x,y in zip(a,b)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a):return math.sqrt(dot(a,a))
def transform(m,p):return [sum(m[i][j]*p[j] for j in range(3))+m[i][3] for i in range(3)]
def rod(p,pivot,axis,degrees):
    v=sub(p,pivot);a=math.radians(degrees);c=math.cos(a);s=math.sin(a);ax=[x/norm(axis) for x in axis];r=cross(ax,v)
    return [pivot[i]+v[i]*c+r[i]*s+ax[i]*dot(ax,v)*(1-c) for i in range(3)]
def posed(g,name,p,t):
    r=g['parts'][name];travel=r['travel'];a=r['axisUE'];pivot=r['localPivotUECm']
    clamp=lambda v:max(0,min(1,v))
    if 'strokeCm' in travel:
        lo,hi=travel['during'];u=clamp((t-lo)/(hi-lo));q=[p[i]+a[i]*travel['strokeCm']*u for i in range(3)]
    else:
        if 'openAngleDeg' in travel:lo,hi=travel['closesDuring'];angle=travel['openAngleDeg']*(1-clamp((t-lo)/(hi-lo)))
        else:lo,hi=travel.get('during',[0,1]);angle=travel['angleDeg']*clamp((t-lo)/(hi-lo))
        q=rod(p,pivot,a,-angle) # reflected ordinary axis, as independently confirmed by the native matrices
    return q if r['parent']=='ship' else posed(g,r['parent'],q,t)
def area(p):return sum(norm(cross(sub(p[i],p[0]),sub(p[i+1],p[0])))/2 for i in range(1,len(p)-1))
def clip(poly,n,h):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da=dot(n,a)+h;db=dot(n,b)+h
        if da<=1e-7:out.append(a)
        if (da<0)!=(db<0):out.append([a[i]+(b[i]-a[i])*da/(da-db) for i in range(3)])
    return out
verts=scene['liner']['vertices'];ind=scene['liner']['triangles'];tris=[([verts[i] for i in ind[j:j+3]],j//3) for j in range(0,len(ind),3)]
hits=[]
for gid,g in mechanisms['landingGear'].items():
    for t in ('0.00','0.30','0.50','0.85','1.00'):
        for piece in data['pieces']:
            if piece['file'] not in g['shipSpace'] or 'door' in piece['name']:continue
            v=[transform(g['shipSpace'][piece['file']][t],p) for p in piece['V']]
            cen=[sum(p[i] for p in v)/len(v) for i in range(3)];lo=[min(p[i] for p in v) for i in range(3)];hi=[max(p[i] for p in v) for i in range(3)]
            planes=[];seen=set()
            faces=itertools.combinations(range(len(v)),3) if len(v)<=16 else piece['F']
            for f in faces:
                a,b,c=[v[i] for i in f[:3]];n=cross(sub(b,a),sub(c,a));l=norm(n)
                if l<1e-9:continue
                n=[x/l for x in n]
                if dot(n,sub(cen,a))>0:n=[-x for x in n]
                h=-dot(n,a)
                if max(dot(n,p)+h for p in v)>1e-4:continue
                key=tuple(round(x,5) for x in n+[h])
                if key not in seen:seen.add(key);planes.append((n,h))
            assert len(planes)>=4,piece['name']
            # Hollow tube face subsets may omit an axial end constraint. Keep the
            # clipped liner inside the actual transformed gear bounds (MAIN455).
            for axis in range(3):
                positive=[0.,0.,0.];positive[axis]=1.
                negative=[0.,0.,0.];negative[axis]=-1.
                planes.extend([(positive,-hi[axis]),(negative,lo[axis])])
            polygons=[]
            for tri,index in tris:
                if any(max(p[j] for p in tri)<lo[j] or min(p[j] for p in tri)>hi[j] for j in range(3)):continue
                poly=tri
                for n,h in planes:
                    poly=clip(poly,n,h)
                    if len(poly)<3:break
                if len(poly)>=3 and area(poly)>.001:polygons.append(dict(linerTriangle=index,areaCm2=area(poly),points=poly))
            if polygons:
                ps=[p for poly in polygons for p in poly['points']]
                hits.append(dict(gear=gid,t=float(t),part=piece['name'],bounds=[[min(p[j] for p in ps) for j in range(3)],[max(p[j] for p in ps) for j in range(3)]],polygons=polygons))
write(E/'liner-intersections.json',dict(source='P0 SM_C03_Interior / inner_liner, unchanged in P1; clip source triangles against the solid outer envelope of each gear piece at the frozen ship-space poses.',
    native='native-current.json',hits=hits,repairBounds={n:dict(**g['bayConceptUECm'],zBelow=-40) for n,g in mechanisms['landingGear'].items()},
    scope='Cut only under-deck lining within three existing gear bays; keep deck, cabin-facing geometry, hull outline and every joint unchanged. Final clipped boundary must include swept gear/door clearance.'))
# Localize the additional actual Chaos overlap at t=.72 without relying on collision margins.
g=mechanisms['landingGear']['gear_nose'];pad=next(p for p in data['pieces'] if p['name']=='gear_nose_pad');doorHits=[]
for ti in range(69,76):
    t=ti/100.;pv=[posed(g,pad['file'],p,t) for p in pad['V']];cen=[sum(p[i] for p in pv)/len(pv) for i in range(3)];planes=[]
    for f in pad['F']:
        a,b,c=[pv[i] for i in f[:3]];n=cross(sub(b,a),sub(c,a));l=norm(n)
        if l<1e-9:continue
        n=[x/l for x in n]
        if dot(n,sub(cen,a))>0:n=[-x for x in n]
        h=-dot(n,a)
        if max(dot(n,p)+h for p in pv)<.001:planes.append((n,h))
    for door in data['pieces']:
        if not door['name'].startswith('gear_nose_door'):continue
        vv=[posed(g,door['file'],p,t) for p in door['V']]
        polygons=[]
        for f in door['F']:
            for i in range(1,len(f)-1):
                poly=[vv[j] for j in (f[0],f[i],f[i+1])]
                for n,h in planes:
                    poly=clip(poly,n,h)
                    if len(poly)<3:break
                if len(poly)>=3 and area(poly)>.0001:polygons.append(dict(points=poly,areaCm2=area(poly)))
        if polygons:doorHits.append(dict(t=t,door=door['name'],polygons=polygons))
write(E/'nose-door-contact.json',dict(method='Source door triangles clipped against source pad solid, using documented axis/stage travel with reflected-angle convention. Native overlap observed at t=.72.',meshIntersections=doorHits))
F=E/'figures';F.mkdir(exist_ok=True)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
im=Image.new('RGB',(1500,910),'#14232d');draw=ImageDraw.Draw(im)
draw.text((35,20),'MAIN454  发现起落架与旧内衬干涉',font=font(32),fill='#e7eef0')
draw.text((35,72),'CPU 几何定位图 · 原生碰撞与冻结源三角交叉复核 · 不是游戏实拍',font=font(21),fill='#a7bec8')
for column,(gid,y,title) in enumerate((('gear_nose',0,'前起落架 · Y = 0'),('gear_main_right',340,'右主起落架 · Y = 340'))):
    g=mechanisms['landingGear'][gid];x0=g['bayConceptUECm']['x'][0]-65;x1=g['bayConceptUECm']['x'][1]+65;scale=600/(x1-x0)
    def pos(p):return (65+column*745+(p[0]-x0)*scale,740-(p[2]+280)*1.65)
    draw.text((60+column*745,130),title,font=font(25),fill='#dce5e9')
    for z,label in ((-40,'甲板底面'),(-260,'地面')):
        a,b=pos([x0,0,z]),pos([x1,0,z]);draw.line([a,b],fill='#667c89',width=3);draw.text((a[0]+5,a[1]-26),label,font=font(18),fill='#aabac3')
    for tri,index in tris:
        q=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if (a[1]<y)!=(b[1]<y):q.append([a[j]+(b[j]-a[j])*(y-a[1])/(b[1]-a[1]) for j in range(3)])
        if len(q)==2 and all(x0<=p[0]<=x1 and p[2]<-40 for p in q):draw.line([pos(p) for p in q],fill='#f48d7e',width=4)
    for t,color in (('0.00','#516d7e'),('1.00','#70d4d2')):
        for piece in data['pieces']:
            if piece['file'] not in g['shipSpace'] or 'door' in piece['name']:continue
            v=[transform(g['shipSpace'][piece['file']][t],p) for p in piece['V']]
            for face in piece['F']:draw.line([pos(v[i]) for i in face+[face[0]]],fill=color,width=1)
    for row in hits:
        if row['gear']==gid and row['t']==1:
            for poly in row['polygons']:draw.line([pos(p) for p in poly['points']+[poly['points'][0]]],fill='#ffbd70',width=3)
draw.text((35,805),'青色：收起机构    灰蓝：放下机构    红色：旧内衬剖线    橙色：实算交叠区域',font=font(22),fill='#e2e8e9')
draw.text((35,850),'最小返修：只处理三个舱位内、甲板底面以下的内衬；不动轮廓、支柱和运动路径。',font=font(22),fill='#a7bec8')
im.save(F/'gear-liner-contact.png')
r=read(E/'rover-current.json');rover=read(Path(r['folder'])/'native.json')
im=Image.new('RGB',(1500,900),'#14232d');draw=ImageDraw.Draw(im)
draw.text((35,20),'MAIN454  现装搬运车与新坡边',font=font(32),fill='#e7eef0')
draw.text((35,72),'CPU 原生接触测试 · 使用现装车体碰撞网格与 8.5 cm 轮半径 · 非游戏实拍',font=font(21),fill='#a7bec8')
for i,row in enumerate(rover['routes']):
    yy=140+i*205;draw.text((45,yy),{'fore':'甲板前坡边','aft':'甲板后坡边','ground':'落地坡边'}[row['route']],font=font(24),fill='#70d4d2')
    trace=[s for s in row['trace'] if s['direction']==0];low=min(s['origin'][2] for s in trace)
    pts=[(320+s['u']*650,yy+125-(s['origin'][2]-low)*6) for s in trace];draw.line(pts,fill='#efb966',width=4)
    draw.text((1020,yy+20),f"{'通过' if row['passed'] else '未通过'} · 上下双向",font=font(23),fill='#dce8e7')
    draw.text((1020,yy+60),f"最大倾角 {row['maxTiltDegrees']:.2f}°",font=font(21),fill='#a7bec8')
    draw.text((1020,yy+95),f"轮底间隙 {row['maxWheelGapCm']:.3f} cm",font=font(21),fill='#a7bec8')
draw.text((35,790),'曲线为搬运车原生贴地试件的车体高度；新坡边可供车体通过。',font=font(23),fill='#dce8e7')
draw.text((35,835),'正式装卸仍需接入车体俯仰 / 横滚与货梯时序，不能用这张图宣称完整装货已完成。',font=font(21),fill='#a7bec8')
im.save(F/'rover-ramp-contact.png')
write(E/'figures/index.json',dict(kind='CPU native/source diagnostics, not gameplay',images=[dict(path=str(p),sha256=sha(p)) for p in F.glob('*.png')]))
print(dict(intersectionGroups=len(hits),noseDoorIntersections=len(doorHits),roverPassed=rover['passed'],images=2))

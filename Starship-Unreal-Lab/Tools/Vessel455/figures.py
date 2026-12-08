"""Two small CPU evidence diagrams, never presented as gameplay screenshots."""
import sys,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel455';F=E/'figures';F.mkdir(exist_ok=True)
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
n=read(Path(read(E/'native-current.json')['folder'])/'native.json');g=read(Path(read(E/'repair-current.json')['folder'])/'native.json')
assert n['passed'] and g['passed']
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def canvas(title,sub):
 im=Image.new('RGB',(1500,900),'#13232d');d=ImageDraw.Draw(im);d.text((35,22),title,font=font(31),fill='#edf3f4');d.text((35,72),sub,font=font(20),fill='#9fb7c2');return im,d
im,d=canvas('MAIN455  雪鸮四货位装卸已跑通','原生无图形运行数据 · 不是游戏实拍 · 32 U 装入 → 卸出 → 最后归位')
def p(v):return (65+(v[0]+1580)*.65,780-(v[1]+1400)*.38)
def rect(lo,hi,fill,outline=None):
 a=p(lo);b=p(hi);d.rectangle([min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])],fill=fill,outline=outline,width=2)
rect([-1450,-440],[-50,295],'#253d49','#647e8b')
d.text((180,143),'船内（俯视）',font=font(23),fill='#e0e9ee')
colors=['#68dbcf','#87baf4','#e2bf74','#cf9fd9']
for j,x in enumerate([-200,-460,-720,-980]):
 rect([x-120,-140],[x+120,108],'#3d5662',colors[j]);a=p([x,20]);d.text((a[0]-50,a[1]),f'货位 {j+1}',font=font(21),fill=colors[j]);d.text((a[0]-42,a[1]+30),'8 / 8 U',font=font(20),fill='#edf2f4')
rect([-870,-700],[-650,-500],'#3b4b51','#d4e1e4');a=p([-760,-600]);d.text((a[0]-43,a[1]-10),'货梯',font=font(21),fill='#f1f3e8')
for j in range(4):
 points=[p(x['rover']) for x in n['trace'] if not x['outbound'] and x['remaining']==4-j]
 if len(points)>1:d.line(points,fill=colors[j],width=3)
 pts=[p(x['rover']) for x in n['trace'] if x['outbound'] and x['remaining']==4-j and x['phase']==3]
 if len(pts)>1:d.line(pts,fill=colors[j],width=2)
 a=p([-1030+j*180,-1250]);d.rectangle((a[0]-28,a[1]-23,a[0]+28,a[1]+23),fill='#344853',outline=colors[j],width=2);d.text((a[0]-18,a[1]-14),'8 U',font=font(18),fill=colors[j])
d.text((100,790),'四批卸货分别入库；待卸量归零后，仍等待搬运车归位。',font=font(21),fill='#cbdde4')
for y,a,b in [(180,'32 U','四货位实际装入/卸出'),(300,'0','船体与地面交叠'),(420,f"{n['maxTiltDegrees']:.2f}°",'最大随坡倾角'),(540,f"{n['maxWheelGapCm']:.3f} cm",'采样最大轮底差')]:
 d.text((1140,y),a,font=font(34),fill='#7bdacf');d.text((1130,y+50),b,font=font(19),fill='#b2c8d0')
d.text((1130,690),'受阻冻结 → 移开续作',font=font(20),fill='#e2bf74')
d.text((35,851),'仅隔离货运与几何已验；完整客户端、港口适配和换船仍未完成。',font=font(19),fill='#98b1be')
im.save(F/'cargo-loop.png')

im,d=canvas('MAIN455  起落架两项干涉已消除','三件修订 FBX 原生导入 + 401 个收放位置复测 · CPU 证据，不是游戏实拍')
scene=read(E/'repair-scene.json');old=read(LAB/'Automation/Evidence/Vessel454/scene.json')
src=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms'
m=read(src/'data/mechanisms-p1.json');parts=read(src/'data/m1.json')['pieces']
def section(s,y,x0,x1):
 v=s['liner']['vertices'];ix=s['liner']['triangles'];lines=[]
 for i in range(0,len(ix),3):
  vs=[v[k] for k in ix[i:i+3]];q=[]
  for a,b in zip(vs,vs[1:]+vs[:1]):
   if (a[1]<y)!=(b[1]<y):q.append([a[k]+(b[k]-a[k])*(y-a[1])/(b[1]-a[1]) for k in range(3)])
  if len(q)==2 and all(x0<=p[0]<=x1 and p[2]<-40 for p in q):lines.append(q)
 return lines
for col,(id,y,x0,x1,label) in enumerate([('gear_nose',0,260,550,'前架：内衬裁口 + 舱门内面让位'),('gear_main_right',340,-1470,-1120,'主架：下部内衬裁口')]):
 def xy(v):return (55+col*750+(v[0]-x0)*620/(x1-x0),745-(v[2]+280)*1.75)
 d.text((50+col*750,130),label,font=font(24),fill='#deeaef')
 for z in (-40,-260):d.line([xy([x0,0,z]),xy([x1,0,z])],fill='#5c7380',width=2)
 for a,b in section(old,y,x0,x1):d.line([xy(a),xy(b)],fill='#d3736a',width=3)
 for a,b in section(scene,y,x0,x1):d.line([xy(a),xy(b)],fill='#7adacd',width=5)
 gear=m['landingGear'][id]
 for t,color in [('0.00','#526f80'),('1.00','#d7e7ed')]:
  for part in parts:
   if part['file'] not in gear['shipSpace'] or 'door' in part['name']:continue
   mat=gear['shipSpace'][part['file']][t]
   vv=[[sum(mat[i][j]*p[j] for j in range(3))+mat[i][3] for i in range(3)] for p in part['V']]
   for face in part['F']:d.line([xy(vv[i]) for i in face+[face[0]]],fill=color,width=1)
 d.text((70+col*750,760),'原内衬',font=font(18),fill='#d3736a');d.text((180+col*750,760),'保留内衬',font=font(18),fill='#7adacd');d.text((320+col*750,760),'放下 / 收起',font=font(18),fill='#d7e7ed')
d.text((45,817),'原生阻挡接触：0；主架舱门最小余量作者三角复核为 0.30 cm，仍按工程灰模记录。',font=font(22),fill='#cfdee5')
d.text((45,858),'收放为采样验收，未宣称连续数学证明、真实承力或 GPU 外观通过。',font=font(18),fill='#94b2c0')
im.save(F/'gear-repair.png')
write(F/'index.json',[dict(path=str(p),sha256=sha(p),kind='CPU diagram from native evidence, not gameplay') for p in F.glob('*.png')])

# Correct the previous diagnostic's out-of-bounds clipped polygon without altering
# its retained evidence. Native vertices have always been the acceptance source.
prior=read(Path(read(LAB/'Automation/Evidence/Vessel454/native-current.json')['folder'])/'native.json')
minimum=min((b['min'][0],x['t'],b['part']) for x in prior['states'] for b in x['bounds'] if 'Door' not in b['part'])
clips=read(LAB/'Automation/Evidence/Vessel454/liner-intersections.json')
clip_min=min(x['bounds'][0][0] for x in clips['hits'])
write(E/'diagnostic-correction.json',dict(previousClippedPolygonMinX=clip_min,nativeLegMinX=minimum[0],part=minimum[2],
 cause='Previous half-space clipping omitted explicit end/AABB bounds for a hollow outer tube. A clipped liner polygon could extend outside the gear; its -1425 extent was not a native vertex/contact extent.',
 result='Author -1394.2 cm leg extent agrees with native data. Remove the old -1425 claim from future specifications; retain prior evidence and approved revised mesh, no repackage requested.',
 oldReport=str(LAB/'Automation/Evidence/Vessel454/liner-intersections.json')))
print('two native-evidence CPU diagrams and diagnostic erratum written')

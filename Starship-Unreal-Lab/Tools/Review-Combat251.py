"""Independent MAIN251 measurements and P1 policy fixtures; no image or author writes."""
from pathlib import Path
import sys,json,math,importlib.util,collections
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent;OUT=LAB/'Automation/Evidence/Deliveries251-20261030'
sys.path.insert(0,str(LAB/'Tools'));import Combat251Policy as Q
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-COMBAT-01-visual-integration-v1/staging-p0'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf-8')
def main():
 checks=[];fixtures=[]
 def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
 # Native render buffers and prior mesh comparisons prove mesh continuity separately.
 metrics=read(P/'data/metrics.json')['shots'];shots=read(P/'data/cameras.json')['shots']
 for sh in shots:
  sid=sh['id'];reported=metrics[sid]
  rgba=np.asarray(Image.open(P/'renders'/(sid+'_id.png')).convert('RGB'));bits=rgba>127
  code=bits[:,:,0]*4+bits[:,:,1]*2+bits[:,:,2];mask=code==1;rows,cols=np.where(mask)
  bounds=[int(cols.min()),int(rows.min()),int(cols.max())+1,int(rows.max())+1] if len(rows) else None
  ck(sid+' independent ID target mask',int(mask.sum())==reported['targetPixels'] and bounds==reported['targetBBoxPx'])
  occupied=np.zeros(mask.shape,dtype=bool)
  for name,box in reported['hudBoxes1080'].items():
   if name=='target_frame':continue
   x0,y0,x1,y1=[int(round(x)) for x in box];occupied[max(0,y0):min(1080,y1),max(0,x0):min(1920,x1)]=True
  frac=round(float((occupied&mask).sum())/max(1,int(mask.sum())),4)
  ck(sid+' old HUD overlap independently reproduced',frac==reported['hudOverTarget'],frac)
  blockers=[r for n,r in reported['hudBoxes1080'].items() if n not in ('offscreen_arrow','distance_pill','target_frame','target_tag','page','page_group')]
  blockers += [r for n,r in reported['protected1080'].items() if n not in ('page',)]
  blockers += [[1508,32,1888,200],[1508,212,1888,260]]
  if sh['view']=='seated':blockers.append([0,703,1920,1080])
  tg=sh['target'];result=Q.target_layout(tg['screen'],tg['centrePx'],list(tg['bboxPx'].values()),blockers,active=sh['beat']!='S5')
  if tg['screen']=='on':ck(sid+' never offscreen arrow while onscreen',result['mode']!='arrow')
  for line in result['lines']:
   x0,y0,x1,y1=line;ck(sid+' stroke outside opaque UI',not any(Q.overlap([x0-.5,y0-.5,x1+.5,y1+.5],b) for b in blockers))
  if sid=='S2-sea':
   now=np.zeros(mask.shape,dtype=bool)
   for box in blockers:
    x0,y0,x1,y1=[int(round(x)) for x in box];now[max(0,y0):min(1080,y1),max(0,x0):min(1920,x1)]=True
   newfrac=float((now&mask).sum())/max(1,int(mask.sum()))
   ck('C01-I01 compact HUD frees S2 target pixels',newfrac==0 and result['mode']=='frame',dict(before=frac,after=newfrac))
  if sid in ('S1-ext','S3-ext','S4-ext'):ck(sid+' retains partial frame at real centre',result['mode']=='frame' and result['centre']==tg['centrePx'])
  fixtures.append(dict(id=sid,input=dict(screen=tg['screen'],centre=tg['centrePx'],size=list(tg['bboxPx'].values()),blockers=blockers,active=sh['beat']!='S5'),expected=result))
 for name,kwargs,expected in [
  ('all corners under explicit page',dict(screen='on',centre=[1700,350],size=[70,70],blockers=[[1508,32,1888,980]]),'hidden'),
  ('own hull blocks onscreen target',dict(screen='on',centre=[900,350],size=[70,70],blockers=[],occluded=True),'hidden'),
  ('pause',dict(screen='off',centre=[2200,500],size=[70,70],blockers=[],held=True),'hidden'),
  ('terminal',dict(screen='behind',centre=[200,500],size=[70,70],blockers=[],terminal=True),'hidden'),
  ('unknown bearing',dict(screen='behind',centre=[960,540],size=[70,70],blockers=[]),'hidden'),
  ('true offscreen',dict(screen='off',centre=[2100,500],size=[70,70],blockers=[]),'arrow')]:
  result=Q.target_layout(**kwargs);ck(name,result['mode']==expected);fixtures.append(dict(id=name,input=kwargs,expected=result))
 params=[]
 for view,fov in [('external',52.),('seated',76.)]:
  for metres in (20,45,80,140,240):
   outputs=[]
   for width,height in ((1920,1080),(1280,720)):
    r=Q.tracer_parameters(metres*100,fov,width,height)
    ck(view+str(metres)+str(height)+' bounded readable tracer candidate',10<=r['SizeCm'][1]<=60 and r['SizeCm'][0]==400 and r['projectedWidthPx']>=r['targetWidthPx']-.001 and not r['Enabled'])
    params.append(dict(view=view,depthCm=metres*100,resolution=[width,height],parameters=r));outputs.append(r['SizeCm'][1])
   ck(view+str(metres)+' resolution-independent world size',abs(outputs[0]-outputs[1])<1e-9)
 ck('invalid camera depth disables FX',not Q.tracer_parameters(-1,52,1280,720,True)['Enabled'])
 write(OUT/'combat-independent.json',dict(passed=all(c['passed'] for c in checks),checks=checks,scope='CPU pixel accounting and engineering policy fixtures; not runtime UI or GPU verification'))
 write(OUT/'combat-policy-fixtures.json',dict(fixtures=fixtures))
 write(OUT/'GP008-runtime-candidate.json',dict(implementedInGame=False,gpuVerified=False,parameters=params,rules=['Tracer width only, length/lifetime/frequency unchanged','Intensity baseline 1; energy-normalized alternate requires GPU A/B','No activation without validated new events; Enabled false by default','No fog, bloom or full-screen fill compensation']))
 print(json.dumps(dict(checks=len(checks),failed=[x for x in checks if not x['passed']]),ensure_ascii=False));assert all(c['passed'] for c in checks)
if __name__=='__main__':main()

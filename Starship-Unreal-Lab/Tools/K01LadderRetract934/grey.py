"""Object-only grey review of the two repairs, rendered from real FBX at the recorded retraction pose."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent;lab=here.parents[1];ev=lab/'Automation/Evidence';out=ev/here.name
sys.path.insert(0,str(lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx as fbx
def read(p):return json.loads(p.read_bytes())
samples=read(Path(read(out/'result.json')['directory'])/'phase-110.json')['presentationMetrics']['samples']
models={}
for folder in ['K01ServiceLadder930','K01RoofLadder931','K01FlushLadder932','K01LadderRim933',here.name]:
 d=ev/folder/'model'
 for k,row in read(d/'manifest.json')['parts'].items():models[row['asset']]=(d/row['fbx'],k)
def unit(v):return v/np.linalg.norm(v)
def vec(s):return np.array([float(i.split('=')[1]) for i in s.split()])
def rotation(p,y,r):
 sp,sy,sr=np.sin(np.radians([p,y,r]));cp,cy,cr=np.cos(np.radians([p,y,r]))
 return np.array([[cp*cy,cp*sy,sp],[sr*sp*cy-cr*sy,sr*sp*sy+cr*cy,-sr*cp],[-cr*sp*cy-sr*sy,cy*sr-cr*sp*sy,cr*cp]])
cache={}
def part(a):
 key=a['asset'].split('.')[0];f,k=models[key]
 if key not in cache:
  data=fbx.batch_models(f,{k})[k];cache[key]=(data['V']*[100,-100,100],data['corners'][fbx.triangles(data)])
 v,t=cache[key]
 return ((v*vec(a['scale']))@rotation(*vec(a['rotation']))+vec(a['location']))[t]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
def draw_pose(index,axis,center,height,zoom):
 tri=[];colors=[]
 for key,m in samples[index]['meshParts'].items():
  n=key.removeprefix('Roof931')
  if not n.startswith(('Flight','Step','Mounts','Hand','GripStem','Standoff')):continue
  pts=part(m)
  if zoom:pts=pts[(pts.mean(1)[:,2]>299)&(pts.mean(1)[:,0]>390)]
  elif n=='Mounts':pts=pts[pts.mean(1)[:,2]<308]
  tri.extend(pts);colors.extend([140 if n=='Mounts' else 215 if n.startswith(('Flight','Hand')) else 181]*len(pts))
 T=np.asarray(tri);d=unit(np.array(axis));right=unit(np.cross(d,[0,0,1]));up=unit(np.cross(right,d));Q=T-center
 xy=np.stack([Q@right,-(Q@up)],axis=-1)*700/height+[248,350]
 norm=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);norm/=np.maximum(1.e-8,np.linalg.norm(norm,axis=1))[:,None]
 v=(np.array(colors)*(.63+.37*np.abs(norm@unit(np.array([-.25,-.68,.7]))))).astype(int)
 im=Image.new('RGB',(496,700),'#30363a');paint=ImageDraw.Draw(im)
 for j in np.argsort((Q@d).mean(1)):
  val=int(v[j]);paint.polygon([tuple(p) for p in xy[j]],fill=(val,val,val))
 return im.resize((248,350),Image.Resampling.LANCZOS)
panel=Image.new('RGB',(744,389),'#172125');draw=ImageDraw.Draw(panel)
for i,(label,frame,eye,center,height,zoom) in enumerate([
 ('舷侧 · 梯节退入舱内',93,[.67,-.74,.12],[365,-343,197],231,False),
 ('斜侧 · 折叠后的梯节',94,[-.87,-.49,.14],[365,-343,197],231,False),
 ('顶视 · 扶手与导槽',88,[.65,-.08,.8],[401,-287,330],70,True)]):
 panel.paste(draw_pose(frame,eye,center,height,zoom),(i*248,39));draw.text((i*248+8,7),label,font=font,fill='white')
panel.save(out/'review/grey-views.jpg',quality=95)

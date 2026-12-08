"""Seat projection of the four old faces and native C-prime triangles, 0.5px sampling."""
import json,sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review381'
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/candidate-p1'
sys.path.insert(0,str(PKG/'source'));import fbx_raw as f
old=f.model_mesh(LAB/'SourceData/FBX/batch_010.fbx','part_01838')
new=f.model_mesh(PKG/'fbx/batch_010_part_01838.fbx','part_01838')
native=json.loads((OUT/'native/reload.json').read_bytes())
ov=np.asarray(old['vertices'])[np.asarray(old['polygons'])]*[100,-100,100]
sv=np.asarray(new['vertices'])[np.asarray(new['polygons'])]*[100,-100,100]
nv=np.asarray(native['positions'])[np.asarray(native['indices']).reshape(-1,3)]
# Match only new faces by native imported geometry; the unchanged 102 are separately checked.
chosen=[]
for tri in sv[102:]:
 delta=np.max(np.min(np.linalg.norm(nv[:,None,:,:]-tri[None,:,None,:],axis=-1),axis=-1),axis=-1)
 i=int(np.argmin(delta));assert delta[i]<.002;chosen.append(nv[i])
rows=[]
for height in [720,1080]:
 w=height*16//9;h=height;scale=w/2/math.tan(math.radians(38))
 def raster(tris):
  p=tris-np.array([725,0,187]);assert p[:,:,0].min()>0
  xy=np.stack([w/2+scale*p[:,:,1]/p[:,:,0],h/2-scale*p[:,:,2]/p[:,:,0]],axis=-1)
  im=Image.new('1',(w*2,h*2));draw=ImageDraw.Draw(im)
  for tri in xy:draw.polygon([tuple(pt*2) for pt in tri],fill=1)
  return np.asarray(im)
 a=raster(ov[[68,69,70,71]]);b=raster(np.asarray(chosen))
 widths=[]
 for left,right in [(0,w),(w,2*w)]:
  aw=[];bw=[]
  for y in range(h*2):
   x=np.where(a[y,left:right])[0];z=np.where(b[y,left:right])[0]
   aw.append((x[-1]-x[0]+1)/2 if len(x) else 0);bw.append((z[-1]-z[0]+1)/2 if len(z) else 0)
  widths.append(dict(baselineMaxPx=max(aw),candidateMaxPx=max(bw),maxRowIncreasePx=max(y-x for x,y in zip(aw,bw))))
 rows.append(dict(height=height,sampleStepPx=.5,unoccludedMasks=True,newCoveredSamples=int((b&~a).sum()),removedCoveredSamples=int((a&~b).sum()),widths=widths))
(OUT/'seat-native-projection.json').write_text(json.dumps(dict(samples=rows,note='Finite half-pixel raster of native triangles; excludes occlusion by glass/frame, not a GPU silhouette guarantee.'),indent=2),'utf8')
print(json.dumps(rows))

"""Build two real roof pockets and fit the side cassette between the shell and the corridor wall."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Transom920.model.inspect import base
from K01ServiceLadder930 import geometry as g
from Exterior748.model import clip
ev=here.parents[1]/'Automation/Evidence';out=ev/here.name;model=out/'model';model.mkdir(parents=True,exist_ok=True)
io=g.io;io.HERE=model;parts={}
def save(key,mesh,mats,folder,pivot=(0,0,0)):
 old=json.loads((ev/folder/'model/manifest.json').read_bytes())['parts'][key]
 io.ORIGINS[key]=np.array(pivot);io.ASSET=old['asset'].split('/Meshes/')[0]
 parts[key]=io.register(key,mesh,mats,['UVMap','UV1'],old['sha256'],dict(sourcePivotCm=list(pivot)))
def surface(folder,key):
 d=ev/folder/'model';r=json.loads((d/'manifest.json').read_bytes())['parts'][key]
 return io.read_surface(io.source.batch_models(d/r['fbx'],{key})[key],100,np.array(r['pivotCm'])),r
body,row,_=base(ev/'K01FlushLadder932/model')
original=body
skinrow,_,_=base(ev/'K01RoofLadder931/model');v=np.asarray(skinrow.faces)[:,:,:3].reshape(-1,3)
tree=BVHTree.FromPolygons(v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),all_triangles=True)
def roof(x,y):return tree.ray_cast((x,y,600),(0,0,-1),700)[0].z
def skin(x,z):return tree.ray_cast((x,-600,z),(0,1,0),600)[0].y
bay=io.Surface()
for x in (329.,401.):
 outline=g.outline(x-3.55,x+3.55,-312.7,-262.3,2.8)
 result=io.Surface();cut=0
 for tri,slot in zip(original.faces,original.slots):
  p=tri[:,:3]
  if p[:,0].min()>x+3.55 or p[:,0].max()<x-3.55 or p[:,1].min()>-262.3 or p[:,1].max()<-312.7 or p[:,2].max()<305:
   result.add(tri,slot);continue
  swapped=tri.copy();swapped[:,[1,2]]=swapped[:,[2,1]]
  inner,rim=clip(swapped,outline,True)
  if inner is None or len(inner)<3:
   result.add(tri,slot);continue
  inner[:,[1,2]]=inner[:,[2,1]]
  mid=inner[:,:3].mean(0)
  # The accumulated roof has a second return and an inner skin. Cut those too.
  if mid[2]<300:
   result.add(tri,slot);continue
  cut+=1
  for strip in rim:
   strip[:,[1,2]]=strip[:,[2,1]];result.add(strip,slot)
 assert cut>0
 upper=np.array([[u,v,roof(u,v)] for u,v in outline])
 lower=upper.copy();lower[:,2]=(301.1 if x==401 else 302.3)+(lower[:,1]+309)*6.9/43
 g.face(bay,lower,[0,0,1],g.DARK)
 for j in range(len(upper)):
  k=(j+1)%len(upper);mid=(upper[j]+upper[k])/2
  g.face(bay,[upper[j],upper[k],lower[k],lower[j]],[x-mid[0],-287.5-mid[1],0],g.FRAME)
 # Open guide bushings locate each extensible post. The grip clears the upper lip when parked.
 for y in (-309.,-266.):
  root=(305.37 if x==401 else 306.6)+(y+309)*6.9/43
  circle=np.column_stack((np.cos(np.arange(24)*np.pi/12),np.sin(np.arange(24)*np.pi/12)))
  def rim(r,h):return np.c_[np.array([x,y])+r*circle,np.full(24,h)]
  outer_low=rim(2.65,root-4.5);outer_top=rim(2.65,root+.15);inner_top=rim(1.98,root+.15)
  g.band(bay,outer_low,outer_top,g.FRAME);g.band(bay,rim(1.98,root-4.5),inner_top,g.FRAME,True)
  for j in range(24):
   k=(j+1)%24
   g.face(bay,[outer_top[j],outer_top[k],inner_top[k],inner_top[j]],[0,0,1],g.SAGE)
 original=result
save('part_02484',original,row['slotAssets'],'K01FlushLadder932',row['pivotCm'])
# Match the side opening exactly. Its base departs from the roof bevel above the upper tread.
def back(z):return float(np.interp(z,[91,255,275,287,292,300,306],[-340,-340,-336,-334.5,-333.8,-321,-315]))
outline=g.outline(325.,405.,91.,306.,3.5)
for lo,hi in zip([91,255,275,287,292,300],[255,275,287,292,300,306]):
 slab=np.array([[324,lo],[406,lo],[406,hi],[324,hi]])
 poly=np.array([[x,0,z] for x,z in outline]);inside,_=clip(poly,slab)
 if inside is not None:g.face(bay,[[x,back(z),z] for x,_,z in inside],[0,-1,0],g.DARK)
# Re-use the exact old reveal at the opening and trim its inward depth at the new back.
old,_=surface('K01FlushLadder932','SM_K01_FlushBay')
for tri,slot in zip(old.faces,old.slots):
 xyz=tri[:,:3];z=xyz[:,2]
 if z.min()>308:
  if xyz[:,0].min()>340 and xyz[:,0].max()<390:bay.add(tri,g.FRAME)
  continue
 if slot!=1 or not any(abs(y-skin(x,h))<13.0 for x,y,h in xyz):continue
 # Paired front and rear vertices of the original return share XZ coordinates.
 if np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))<.0001:continue
 for lo,hi in zip([90,255,275,287,292,300],[255,275,287,292,300,307]):
  if z.max()<lo or z.min()>hi:continue
  piece,_=clip(tri,np.array([[320,lo],[410,lo],[410,hi],[320,hi]]))
  if piece is None:continue
  # Slice the return against the new back plane, retaining the original bevel.
  zz=piece[:,2];cuty=np.interp(zz,[lo,hi],[back(lo),back(hi)])
  ext=np.c_[piece,piece[:,0]];ext[:,0]=piece[:,1]-cuty
  kept,_=clip(ext,np.array([[-200,89],[0,89],[0,308],[-200,308]]))
  if kept is not None:
   kept[:,0]=kept[:,-1];bay.add(kept[:,:10],g.SAGE)
for x,z in [(x,z) for x in (336.,394.) for z in (107.,196.)]+[(x,z) for x in (339.,391.) for z in (220.,247.,274.,300.)]:
 # A small mounting flange sits on the bay floor. There is no solid casing behind each guide.
 g.slab(bay,(x,back(z)-.55,z),(6.,1.2,4.),g.FRAME,.7)
used=sorted(set(bay.slots));bay.slots=[used.index(i) for i in bay.slots]
save('SM_K01_FlushBay',bay,{list(g.MATERIALS)[i]:list(g.MATERIALS.values())[i] for i in used},'K01FlushLadder932')
# Keep the rigid curved grip. Its straight stems are driven independently from their blind wells.
hand,r=surface('K01RoofLadder931','SM_K01_RoofHandrail')
top=io.Surface()
for f,s in zip(hand.faces,hand.slots):
 if s==1:top.add(f,0)
save('SM_K01_RoofHandrail',top,{'Sage':g.MATERIALS['Sage']},'K01RoofLadder931')
(model/'manifest.json').write_text(json.dumps({'parts':parts},indent=2))

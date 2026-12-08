from pathlib import Path
import sys,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,'Tools/K01LowRidgeA1')
from check_mesh import k1_fbx,KEY
root=Path.cwd()
rows={r['id']:r for r in json.loads((root/'SourceData/import-manifest.json').read_bytes())['parts']}
out=root/'Automation/Evidence/K01LowRidgeA1/model-r3d'
def tree(key,file):
    m=k1_fbx.batch_models(file,{key})[key]
    v=m['V']*[100,-100,100]+rows[key]['origin']
    f=m['corners'][k1_fbx.triangles(m)]
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
outer=tree(KEY,out/'fbx/part_02484.fbx')
report={}
for k in ['part_02239','part_02254','part_02255','part_02341','part_01148']:
 r=rows[k];inner=tree(k,root/'SourceData/FBX'/r['fbx'])
 minima=[]
 # Two cm survey on the actually reformed shoulder. Add both ends to catch
 # the two-cm soffit explicitly, even if the uniform sample misses its side.
 lo,hi=r['boundsMin'],r['boundsMax']
 xs=np.arange(max(-400.23,lo[0]+.023),min(430.,hi[0]),2)
 xs=np.unique(np.r_[xs,min(430.,hi[0]-.023)])
 ys=np.arange(max(159.03,lo[1]+.023),min(333.,hi[1]),2)
 ys=np.unique(np.r_[ys,min(333.,hi[1]-.023)])
 for x in xs:
  for y in ys:
   o=Vector((x,y,500.));d=Vector((0.,0.,-1.))
   a=inner.ray_cast(o,d)[0]
   if a is None or a.z<260:continue
   b=outer.ray_cast(o,d)[0]
   if b is None:continue
   minima.append([round(b.z-a.z,4),round(x,2),round(y,2)])
 report[k]=dict(minimumVerticalCoverCm=min(minima) if minima else None,samples=len(minima),part=r['name'])
assert min(v['minimumVerticalCoverCm'][0] for v in report.values())>1
(out/'door-equipment-cover.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report)

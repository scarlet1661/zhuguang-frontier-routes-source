import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey import *
r=json.loads((model/'manifest.json').read_bytes())['parts']['SM_K01_Roof935Station']
k=r['part']
m=g.io.source.batch_models(model/r['fbx'],{k})[k]
v=m['V']*[100,-100,100];t=m['corners'][g.io.source.triangles(m)]
surface=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
seps=[]
for x in np.arange(88,160,.5):
 for y in np.arange(-310,-265,.5):
  z=surface.ray_cast((x,y,450),(0,0,-1),220)[0]
  assert z is not None
  seps.append([z.z-roof(x,y),x,y])
report=dict(samples=len(seps),minSurfaceOverRoofCm=min(seps),maxSurfaceOverRoofCm=max(seps))
(out/'roof-seam.json').write_text(json.dumps(report,indent=2));print(report)
assert min(seps)[0]>.15

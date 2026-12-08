"""Check clear outbound sightlines through the bores on the exported meshes."""
from pathlib import Path
import sys, json
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
input_model=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'client-model'
sys.path.insert(0,str(HERE))
from shoulder_site import ROOT,load_site,src
OUT=ROOT/'Automation/Evidence/K01Port18Study'
geometry=OUT/input_model
def read(name):return json.loads((geometry/name).read_bytes())
_,trees=load_site()
for k,row in read('manifest.json')['parts'].items():
    m=src.batch_models(geometry/row['fbx'],{k})[k]
    points=m['V']*[100,-100,100]+row['pivotCm']
    tris=m['corners'][src.triangles(m)]
    trees[k]=BVHTree.FromPolygons(points.tolist(),tris.tolist(),all_triangles=True)
result=[]
for site in read('stations.json'):
    axis=np.array(site['axis'],float)
    p=np.array(site['exit'])
    across=np.array([1.,0,0])
    up=np.cross(axis,across)
    samples=[]
    for du,dv in [(0,0),(-2,0),(2,0),(0,-2),(0,2)]:
        virtual=p+across*du+up*dv
        hits=[]
        for k,t in trees.items():
            h,n,i,d=t.ray_cast(virtual+axis*450,-axis,500)
            if h is not None:hits.append((d,k,float((np.array(h)-p)@axis)))
        d,k,rel=min(hits)
        samples.append(dict(first=k,belowExitCm=round(-rel,3)))
    result.append(dict(site=site['name'],samples=samples))
    print(site['name'],[(s['first'],s['belowExitCm']) for s in samples])
report=OUT/'axial-sightlines.json' if input_model=='client-model' else geometry/'axial-sightlines.json'
report.write_text(json.dumps(result,indent=2))
assert all(s['first'] in ('part_02525','part_02526','part_02527','part_02528') and s['belowExitCm']>1
           for row in result for s in row['samples'])

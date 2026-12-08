from pathlib import Path
from collections import Counter
import sys, json
import numpy as np
root = Path.cwd()
sys.path[:0] = [str(root/'Tools/K01LowRidgeA1'),str(root/'Tools/K01FacetedShell828')]
from check_mesh import k1_fbx, KEY
from review_model import load
sys.argv.append('--stern-r1')
rows, parts, _, _ = load()
used={}
for k,r in rows.items():
    if r['kind']=='visual' and k not in parts and np.all(np.array(r['boundsMin'])<=[450,560,410]) and np.all(np.array(r['boundsMax'])>=[-430,100,260]):
        used.setdefault(r['fbx'], set()).add(k)
for disk,keys in used.items():
    parts.update(k1_fbx.batch_models(root/'SourceData/FBX'/disk,keys))
for f in (root/'Tools/K01ShoulderD2/geometry/r2/fbx').glob('*.fbx'):
    parts.update(k1_fbx.batch_models(f,{f.stem}))
eye=np.array([1266.192681,2310.751,515.187958])
P,Y=np.deg2rad([-8.435337,-120.825222])
forward=np.array([np.cos(P)*np.cos(Y),np.cos(P)*np.sin(Y),np.sin(P)])
right=np.array([-np.sin(Y),np.cos(Y),0.]);up=np.cross(forward,right);fl=960/np.tan(np.deg2rad(38))
samples = [(862,470),(872,470),(875,471),(880,471),(900,471),(912,471),(934,472),(950,472),(970,473),(980,474),(992,474),(1000,476),(1009,475),(1020,475),(1041,475),(1045,473),(913,475),(932,476),(962,476),(819,474)]
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import defaultdict
res={}
variants = ('before','r3d') if '--r3d' in sys.argv else ('r3b','r3c')
for variant in variants:
    file=(root/'Automation/Evidence/K01FacetedShell828/stern-r1/fbx/part_02484.fbx') if variant=='before' else (root/('Automation/Evidence/K01LowRidgeA1/model-'+variant+'/fbx/part_02484.fbx'))
    parts[KEY]=k1_fbx.batch_models(file)[KEY]
    tr=[]; info=[]
    for key,m in parts.items():
        v=m['V']*[100,-100,100]+rows[key]['origin']
        t=v[m['corners'][k1_fbx.triangles(m)]]
        sl=np.repeat(m['mat'],m['sizes']-2)
        start=len(tr)
        tr.extend(t);info.extend((key,m['slots'][s],i) for i,s in enumerate(sl))
    t=np.array(tr)
    tree=BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(len(t)*3).reshape(-1,3).tolist(),all_triangles=True)
    pixels=[];counts=Counter()
    for py in range(464,482):
        for px in range(850,1050):
            d=forward+right*((px+.5-960)/fl)-up*((py+.5-540)/fl)
            ray=Vector(d/d.dot(d)**.5)
            hit=tree.ray_cast(Vector(eye),ray)
            if hit[0] is None:continue
            own,sl,ix=info[hit[2]]
            counts[(own,sl)]+=1
            if (px,py) in samples:
                nxt=tree.ray_cast(hit[0]+ray*.015, ray)
                more=None if nxt[0] is None else [info[nxt[2]],round(nxt[3],2)]
                pixels.append([px,py,own,sl,ix,np.asarray(hit[0],dtype=float).round(1).tolist(),more])
    print(variant,counts)
    if '--r3d' not in sys.argv:
        for px in pixels: print(*px)
    res[variant]=dict(counts=[[*k,v] for k,v in counts.items()],pixels=pixels)
(root/'Automation/Evidence/K01LowRidgeA1/review'/('door-spots-r3d.json' if '--r3d' in sys.argv else 'door-spots-hit.json')).write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf8')

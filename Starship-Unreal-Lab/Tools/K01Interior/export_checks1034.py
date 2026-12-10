from pathlib import Path
import sys,json,hashlib
lab=Path(__file__).resolve().parents[2]
g=lab.parent/Path('交付包/Antigravity-逐光美术/K01-GALLEY-SWEEP-H08')
assert hashlib.sha256((g/'galley_sweep_h08.py').read_bytes()).hexdigest()=='0daff8c459db28ea2696a8905ca86beaa40d4e4820be5a5dc83ccfd2c793e7f0'
sys.path.insert(0,str(g))
import galley_sweep_h08 as gem
out=lab/Path('Automation/Evidence/K01Interior1032')/(sys.argv[1] if len(sys.argv)>1 else 'H08R2')
glb=gem.load_glb_meshes(out/'K01-helm.glb')

parts=json.loads((out/'changes.json').read_bytes())['changes']
import math
transforms=[('High left',(-139.65,-211.65,164.8),(0,0,-1),86),('High right',(9.65,-211.65,164.8),(0,0,1),86),('Locker leaf',(-66.3,-196.95,21),(0,0,-1),88),('Oven leaf',(-101.7,-195.7,21),(1,0,0),87),('Mode dial',(-119,-193.98,80.3),(0,-1,0),240),('Heat dial',(-84.4,-193.98,80.3),(0,-1,0),240)]
results={}
for group,pivot,axis,angle in transforms:
 m,=[v for n,v in glb.items() if n.startswith('SM_'+group.replace(' ','_')+'_')]
 rr=[r for r in parts if r['zone']==group]
 ref=[[fn(r['bounds'+t][i] for r in rr) for i in range(3)] for t,fn in [('Min',min),('Max',max)]]
 assert max(abs(a-b) for q,w in zip(m['boundsCm'],ref) for a,b in zip(q,w))<.001
 end=gem.rotate_mesh_ue_hinge(m,pivot,axis,angle)
 back=gem.rotate_mesh_ue_hinge(end,pivot,axis,-angle)
 err=max(math.dist(a,b) for a,b in zip(back['verts'],m['verts']))
 assert err<1e-6
 results[group]=dict(bounds=m['boundsCm'],end=end['boundsCm'],roundtripCm=err)
 print(group,'end',[[round(t,2) for t in row] for row in end['boundsCm']], 'err',round(err,8))
(out/'export-motion.json').write_text(json.dumps(results,indent=2))

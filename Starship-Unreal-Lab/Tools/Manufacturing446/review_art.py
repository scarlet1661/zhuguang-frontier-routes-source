"""Read-only author delivery identity and independent structural probes."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-16-module-manufacturing-v1';E=LAB/'Automation/Evidence/Manufacturing446'
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/Workflow'))
from Session370.capture import read,write,sha
import handoff
packs={}
for name,prefix,count in [('candidate-preview-p0','5d369013',15),('staging-p1','1304b5d1',20),('staging-p0','',23)]:
 p=ART/name;h=sha(p/'SHA256SUMS.txt');assert h.startswith(prefix)
 entries=handoff.verify(p,h);assert len(entries)+1==count,(name,len(entries)+1)
 handoff.record(p,h);packs[name]=dict(path=str(p),sha256sums=h,files=len(entries)+1)
p=ART/'candidate-preview-p0';sys.path.insert(0,str(p/'source'));import fbx_raw
m=fbx_raw.model_mesh(p/'fbx/SM_ColdChainComponent.fbx','SM_ColdChainComponent')
assert m['materials']==['mat_0028'] and len(m['uvs'])==2
assert sum(len(t)-2 for t in m['polygons'])==1492
assert m['global']['UnitScaleFactor']==[1.0]
verts=[(x,-y,z) for x,y,z in m['vertices']]
bounds=[[min(v[i] for v in verts) for i in range(3)],[max(v[i] for v in verts) for i in range(3)]]
assert max(abs(a-b) for a,b in zip(bounds[0],[-81,-42,-50]))<.001
assert max(abs(a-b) for a,b in zip(bounds[1],[81,42,50]))<.001
for n in ('engine.js','view.js'):assert sha(ART/'staging-p1'/n)==sha(ART/'staging-p0'/n)
images=[p/'views'/n for n in ('view-front-right.png','view-rear-left.png')]
images += [ART/f'staging-p1/frames/{h}/{n}.png' for h in (720,1080) for n in ('k01-quote-with-preview','k02-retry-with-preview','k03-install-with-preview')]
write(E/'art-cpu-review.json',dict(passed=True,packages=packs,triangles=1492,slots=['mat_0028'],uvChannels=2,boundsCm=bounds,sourceRulesUnchanged=True,
 directlyInspected={str(p):sha(p) for p in images},visualScope='CPU author model views and six design images, not Unreal rendering.',
 findings=['Module silhouette and cooling unit distinguishable; no model rework justified before native rendering.','Object and state below heading accepted; confirmation, retry, installation remain visible at both resolutions.','Runtime will keep the single failure cause beside the action.','Author rule substitute retry-count cap is not runtime behavior; next pure adapter reads controller fields without deriving rules.'],
 reusedAuthorChecks=['11 raw-FBX checks','34 preview increment checks; old77 not rerun'],installed=False,unrealVerified=False,gpuVerified=False))
print(json.dumps(packs,ensure_ascii=False))

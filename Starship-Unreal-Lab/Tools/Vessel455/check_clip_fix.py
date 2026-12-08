"""Reproduce the MAIN454 oversized extent without rerunning/rewriting old reports."""
import ast,math,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write
src=LAB/'Tools/Vessel454/diagnostics.py'
tree=ast.parse(src.read_text(encoding='utf-8-sig'));ns={'math':math}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef)],type_ignores=[]),str(src),'exec'),ns)
data=read(LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms/data/m1.json')
mech=read(LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms/data/mechanisms-p1.json')
old=read(LAB/'Automation/Evidence/Vessel454/liner-intersections.json');corrected=[];outside=0
for h in old['hits']:
 piece=next(x for x in data['pieces'] if x['name']==h['part']);matrix=mech['landingGear'][h['gear']]['shipSpace'][piece['file']][f"{h['t']:.2f}"]
 v=[ns['transform'](matrix,p) for p in piece['V']];lo=[min(p[i] for p in v) for i in range(3)];hi=[max(p[i] for p in v) for i in range(3)]
 for row in h['polygons']:
  poly=row['points'];outside+=sum(any(p[i]<lo[i]-1e-6 or p[i]>hi[i]+1e-6 for i in range(3)) for p in poly)
  for i in range(3):
   for sign,edge in ((1,hi[i]),(-1,lo[i])):
    normal=[0,0,0];normal[i]=sign;poly=ns['clip'](poly,normal,-sign*edge)
  assert all(all(lo[i]-1e-6<=p[i]<=hi[i]+1e-6 for i in range(3)) for p in poly)
  if len(poly)>=3 and ns['area'](poly)>.001:corrected.append({'gear':h['gear'],'t':h['t'],'part':h['part'],'points':poly})
assert outside>0 and corrected
assert {'gear_nose','gear_main_left','gear_main_right'}=={r['gear'] for r in corrected}
write(LAB/'Automation/Evidence/Vessel455/clip-fix-check.json',dict(passed=True,oldOutOfBoundsPoints=outside,
 correctedMinX=min(p[0] for r in corrected for p in r['points']),originalInterferenceStillDetectedForAllThreeLegs=True,
 oldEvidenceUnchanged=True,sourceFixed=str(src)))
print('bounded clip regression passed; historical evidence retained')

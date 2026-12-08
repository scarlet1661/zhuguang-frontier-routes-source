"""New immutable candidate after changing only the opted-in physical-walk audit."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Review497 import plan_release as planner
p=L/'Tools/Session370/capture.py';b=p.read_bytes();a=b'normal_version in (494,497,498) and SHOTS';assert b.count(a)==1;p.write_bytes(b.replace(a,b'normal_version in (494,497,498,499) and SHOTS',1))
base=L/'Automation/Evidence/Review497';v=read(base/'walk-adjustment.json');v['after']=sha(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterstellar492Audit.inl');write(base/'walk-adjustment.json',v)
text=(L/'Tools/Review497/plan_release.py').read_text('utf8').replace("O=E/'normal'","O=L/'Automation/Evidence/Review499/normal'").replace('MAIN498','MAIN499').replace('campaign_flags(498)','campaign_flags(499)').replace('validate_plan(O,498)','validate_plan(O,499)')
text=text.replace("paths.discard('Automation/Evidence/Review496/asset-integration.json')","paths.update(q.relative_to(L).as_posix() for q in (L/'Tools/Review499').glob('*.py'))\n    paths.discard('Automation/Evidence/Review496/asset-integration.json')")
text=text.replace("scope=prior['scopeReview']+", "scope=prior['scopeReview']+' Opt-in audit now completes sale and loading at station counter before walking back, preserving player/cargo obstruction rules. MAIN498 first walk/menu passed; prior failure retained. '+")
exec(compile(text,str(L/'Tools/Review497/plan_release.py'),'exec'),planner.__dict__)
planner.main()

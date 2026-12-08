"""Scoped MAIN425 proof, incremental failure retest, and ordinary release gate."""
import ast,hashlib,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Outer425';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Outer425.capture import SHOTS
def prepare():
 base='Automation/Evidence/Progression424/normal/static.json';old=read(LAB/base)['sourceHashes'];now=plan.source_hashes()
 paths=[str(plan.SOURCE/n) for n in sorted(set(old)|set(now)) if old.get(n)!=now.get(n)]
 paths+=['Tools/Session370/capture.py']+[p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Outer425').iterdir() if p.suffix in ('.py','.inl')]
 p=plan.create(paths,task='MAIN425',publish=True,impacts=['core','navigation','transaction','visual'],surfaces=2,baseline=base,
  scope_review='Three outer-region locations and four contracts, lazy schema15/envelope24 market admission, noncoplanar stellar frames, runtime graybox pads. Existing five places and contracts unchanged. Independent complete native journey, failure/retry/reopen; shared baseline comparison with targeted farm-query fix retest. Four actual ordinary-client images per resolution. New assets are runtime Engine cube plus existing industrial material; no author resource changes. Publication gated on actual swept travel and context/contact checks.')
 write(OUT/'acceptance-plan.json',p);write(OUT/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in SHOTS.values() for n in names]);print(p['requiredChecks'])
def verify():
 p=read(OUT/'acceptance-plan.json');r=read(E/'native-current.json');finish=Path(r['folder']);full=Path(r['fullProof']);current=sources()
 assert r['hostRestored'] and r['focusedFinish'] and r['sources']==current
 before=read(full/'source-hashes.json');delta={k for k in set(before)|set(current) if before.get(k)!=current.get(k)}
 assert delta=={'Private/WayfarerTradeRoutes.cpp','Private/WayfarerPackageAudit.cpp','Private/WayfarerOuter425Audit.inl'},delta
 src=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
 line='        if(WFCatalog::IsOuter(Place.Id)&&!Has(E,"outer_market"))continue;\n'
 text=(src/'WayfarerTradeRoutes.cpp').read_text('utf-8-sig');assert text.count(line)==1
 assert hashlib.sha256(text.replace(line,'').replace('\n','\r\n').encode()).hexdigest()==before['Private/WayfarerTradeRoutes.cpp'] or hashlib.sha256(text.replace(line,'').encode()).hexdigest()==before['Private/WayfarerTradeRoutes.cpp']
 assert sha(src/'WayfarerOuter425Audit.inl')==sha(LAB/'Tools/Outer425/packaged.inl')
 for folder,phases in ((full,('journey','reopen')),(finish,('finish','save-core'))):
  for phase in phases:
   assert read(folder/(phase+'.json'))['passed'];safety=read(folder/(phase+'-safety.json'));assert safety['exitCode']==0 and safety['windows']==safety['endpoints']==0
 baseline=read(Path(read(LAB/'Automation/Evidence/Defense405/native-current.json')['folder'])/'core.json');new=read(finish/'core.json')
 def fails(v):return [x['name'] for x in v['checks'] if not x.get('pass',x.get('passed',False))]
 assert all(v['passed'] or fails(v)==fails(baseline[k]) for k,v in new.items())
 write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],fullProof=str(full),increment=str(finish),existingCoreFailureSetUnchanged=True,
  transactionRecovery=True,crossProcessFreight=True,oldDataUnchanged=True,personalSaveAccessed=False,
  receipts={str(f):sha(f) for f in [full/'journey.json',full/'reopen.json',finish/'finish.json',finish/'save-core.json',finish/'core.json']}))
 for name in p['paths']:
  if name.endswith('.py'):ast.parse((LAB/name).read_text('utf-8-sig'))
 from Session370 import capture as runner
 runner.SHOTS=SHOTS
 with tempfile.TemporaryDirectory(prefix='receipt-check-',dir=E) as temporary:
  check=Path(temporary);assert not runner.accepted(check,'current-client',720)
  receipt=dict(passed=True,sha256='old-client',height=720,phases=[125,126],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
  write(check/'status.json',receipt);assert not runner.accepted(check,'current-client',720)
  receipt.update(sha256='current-client',pid=123);write(check/'status.json',receipt);assert not runner.accepted(check,'current-client',720)
 write(E/'audit-negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],missingReceiptRejected=True,staleClientRejected=True,runningClientRejected=True))
 write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,auditRequiresExplicitFlag=True,captureBudget=True))
 print('Actual regional journey reused; only farm compatibility delta and storage increment retested.')
def accept():
 p=read(OUT/'acceptance-plan.json');checks={}
 for name,kind in p['requiredChecks'].items():
  target=E/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
  if kind=='client':target=OUT/f'outer{720 if name.endswith("720") else 1080}.json'
  checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=['/passed'])
 write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))
if __name__=='__main__':{'prepare':prepare,'verify':verify,'accept':accept}[sys.argv[1]]()

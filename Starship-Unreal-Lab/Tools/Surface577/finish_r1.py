"""Bind actually inspected r1 frames and promote only the accepted private assets."""
import copy,hashlib,json,statistics,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577';O=E/'normal-r1'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import acceptance
from Surface577.check_r1 import metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def review():
 plan=read(O/'acceptance-plan.json');identity=read(O/'plan.json')['normalExecutableSHA']
 observed=read(E/'visual-observations-r1.json')
 assert observed['passed'] and observed['directlyInspected'] and observed['sha256']==identity
 images=[];times={};native=[];rejected=[]
 for h in (720,1080):
  receipt=O/f'client{h}.json';r=read(receipt)
  assert r['passed'] and r['pid'] is None and r['sha256']==identity
  out=Path(r['output']);p=out/'phase-108.json';m=read(p)['presentationMetrics'];metrics(m)
  native.append(dict(path=str(p),sha256=sha(p),nativeQuery=m['checks']['foundationQueryHit'],
   equipmentQueriesRetained=m['checks']['originalEquipmentQueries'],actualArrival=m['checks']['sameRouteArrived']))
  times[str(h)]={}
  for s in m['samples']:
   img=out/s['file'];images.append(dict(height=h,state=img.stem,path=str(img),sha256=sha(img),sourceReceipt=str(receipt)))
   v=s['frameDeltasMs'];times[str(h)][img.stem]=dict(samples=len(v),medianMs=statistics.median(v),maxMs=max(v))
  mutations=[('query-retention',lambda d:d['checks'].__setitem__('originalEquipmentQueries',False)),
   ('paired-query-transform',lambda d:d['samples'][5]['queries'][0].__setitem__('transform','changed')),
   ('camera',lambda d:d['samples'][1].__setitem__('camera','changed')),
   ('arrival',lambda d:d.__setitem__('arrived',False))]
  for name,mutate in mutations:
   bad=copy.deepcopy(m);mutate(bad)
   try:metrics(bad)
   except AssertionError:rejected.append(dict(height=h,case=name))
   else:raise AssertionError(name)
 cpu=[]
 for name in ('frozen-adoption.json','geometry-dbebc1ed/geometry.json','native-verification.json',
              'revision/admission.json','revision/native-verification.json','connections-cpu.json','connections/native-verification.json'):
  p=E/name;assert read(p)['passed'];cpu.append(dict(path=str(p),sha256=sha(p)))
 write(O/'cpu.json',dict(passed=True,sourceHashes=plan['sourceHashes'],evidence=cpu,currentOrdinaryNative=native,personalSaveAccessed=False))
 write(O/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],rejected=rejected,basis='Mutated current receipts, no extra game runs'))
 write(O/'visual-review.json',dict(observed,images=images,frameTiming=times))
 checks={}
 for name,kind in plan['requiredChecks'].items():
  p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
  checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
 write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
 write(O/'acceptance-verified.json',acceptance.verify(O,577))
 write(E/'originals-r1-for-claude.json',dict(task='MAIN577 r1',ordinaryClient=True,sha256=identity,syntheticSave=True,
  images=images,visualAccepted=True,visualReview=str(E/'visual-observations-r1.json'),
  camera='Actual hub-to-mine route; same ordinary orbit/camera/exposure within each pair. No forward-cockpit benefit claimed.'))
 print('R1 ordinary visual and route evidence accepted.')
def promote():
 assert read(O/'acceptance-verified.json')['passed']
 baseline=read(E/'assembly-source.json');dest=Path(baseline['path']);assert sha(dest)==baseline['sha256']
 back=E/'production-r1-before/assembly.json';assert not back.exists();back.parent.mkdir(parents=True);back.write_bytes(dest.read_bytes())
 assets={}
 for folder in ('revision','connections'):assets.update(read(E/f'{folder}/native-r1/assets.json')['assets'])
 # Preflight all seven assets before writing any production file.
 for rel,h in assets.items():
  assert not (L/rel).exists() and sha(L/'Automation/Work/Release382Assets'/rel)==h
 made=[]
 for rel,h in assets.items():
  p=L/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/'Automation/Work/Release382Assets'/rel).read_bytes())
  made.append(dict(path=rel,sha256=sha(p)))
 dest.write_bytes((E/'assembly-combined.json').read_bytes())
 write(E/'production-install-r1.json',dict(installed=True,files=made,assembly=dict(path=str(dest),sha256=sha(dest),rollback=str(back)),
  personalSaveAccessed=False,authorPackagesChanged=False,oldEquipmentQueriesRetained=True))
 print('Seven private assets installed; three table rows updated, query assets retained.')
def desktop():
 previous=L/'Automation/Evidence/Foundation574/desktop-installation.json';r=read(previous)
 assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
 assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
 r.update(version=577,revision='r1',executableSha256=identity,programReceipt=str(O/'installed.json'),
  priorReceipt=str(previous),buildRoot=str(L/'Builds/Wayfarer-Playable-577-r1/Windows'),
  programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
 write(E/'desktop-installation-r1.json',r)
 print('Desktop MAIN577 r1 verified; original shortcut and save arguments unchanged.')
if __name__=='__main__':{'review':review,'promote':promote,'desktop':desktop}[sys.argv[1]]()

"""Bind observed ordinary images and focused evidence; install only after review."""
import copy
import hashlib
import json
import statistics
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Foundation574';O=E/'normal-r3'
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance,shared_markdown as md
from Foundation574.check import metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())


def review():
 plan=read(O/'acceptance-plan.json');identity=read(O/'plan.json')['normalExecutableSHA']
 observations=read(E/'visual-observations.json');assert observations['passed'] and observations['directlyInspected'] and observations['sha256']==identity
 images=[];times={};native=[];rejected=[]
 for h in (720,1080):
  receipt=O/f'client{h}.json';r=read(receipt);assert r['passed'] and r['pid'] is None and r['sha256']==identity
  out=Path(r['output']);p=out/'phase-108.json';m=read(p)['presentationMetrics'];metrics(m)
  native.append(dict(path=str(p),sha256=sha(p),nativeQuery=m['checks']['foundationQueryHit'],actualArrival=m['checks']['sameRouteArrived']))
  times[str(h)]={}
  for s in m['samples']:
   img=out/s['file'];images.append(dict(height=h,state=img.stem,path=str(img),sha256=sha(img),sourceReceipt=str(receipt)))
   values=s['frameDeltasMs'];times[str(h)][img.stem]=dict(samples=len(values),medianMs=statistics.median(values),maxMs=max(values))
  # Check that the new acceptance cannot silently accept lost collision,
  # different before/after cameras, missing screenshots, or a failed arrival.
  mutations=[('query',lambda d:d['checks'].__setitem__('foundationQueryHit',False)),
             ('pairCamera',lambda d:d['samples'][1].__setitem__('camera','changed')),
             ('missingFrame',lambda d:d['samples'].pop()),
             ('arrival',lambda d:d.__setitem__('arrived',False))]
  for name,mutate in mutations:
   bad=copy.deepcopy(m);mutate(bad)
   try:metrics(bad)
   except AssertionError:rejected.append(dict(height=h,case=name))
   else:raise AssertionError('Checker accepted '+name)
 cpu=[]
 for name in ('candidate-cpu.json','native-verification.json','native-shadow/reload.json'):
  p=E/name;assert read(p)['passed'];cpu.append(dict(path=str(p),sha256=sha(p)))
 write(O/'cpu.json',dict(passed=True,sourceHashes=plan['sourceHashes'],evidence=cpu,currentOrdinaryNative=native,personalSaveAccessed=False))
 write(O/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],rejected=rejected,basis='Mutations of current ordinary receipts; no extra game runs'))
 write(O/'visual-review.json',dict(observations,images=images,frameTiming=times))
 checks={}
 for name,kind in plan['requiredChecks'].items():
  p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
  checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
 write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
 write(O/'acceptance-verified.json',acceptance.verify(O,576))
 write(E/'originals-for-claude.json',dict(task='MAIN576',ordinaryClient=True,sha256=identity,syntheticSave=True,images=images,visualReview=str(E/'visual-observations.json'),
  camera='Actual hub-to-mine route; normal mouse orbit at 2km/700m and ordinary wheel zoom to 160m at berth. No forced ship/world changes. No claimed forward cockpit improvement.'))
 print('Ordinary mother-rock acceptance bound to current images and source.')


def promote():
 assert read(O/'acceptance-verified.json')['passed']
 baseline=read(E/'assembly-source.json');dest=Path(baseline['path']);assert sha(dest)==baseline['sha256']
 back=E/'production-before/assembly.json';assert not back.exists();back.parent.mkdir(parents=True);back.write_bytes(dest.read_bytes())
 assets=read(E/'native-shadow/assets.json')['assets'];made=[]
 for rel,h in assets.items():
  p=L/rel;src=L/'Automation/Work/Release382Assets'/rel
  assert not p.exists() and sha(src)==h
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(src.read_bytes());made.append(dict(path=rel,sha256=sha(p)))
 dest.write_bytes((E/'assembly-candidate.json').read_bytes())
 write(E/'production-install.json',dict(installed=True,files=made,assembly=dict(path=str(dest),sha256=sha(dest),rollback=str(back)),
  personalSaveAccessed=False,authorPackagesChanged=False))
 print('Accepted private mesh and one table row installed; original assembly retained for rollback.')


def desktop():
 r=read(L/'Automation/Evidence/Environment571/desktop-installation.json')
 assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
 assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
 r.update(version=576,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(L/'Automation/Evidence/Environment571/desktop-installation.json'),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
 write(E/'desktop-installation.json',r);print('Desktop MAIN576 confirmed; shortcut and save arguments unchanged.')


if __name__=='__main__':{'review':review,'promote':promote,'desktop':desktop}[sys.argv[1]]()

"""Bind the current ordinary images; promote only an actually accepted sample."""
import copy
import hashlib
import json
import statistics
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
from Surface577.check import metrics
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())

def review():
 plan=read(O/'acceptance-plan.json');identity=read(O/'plan.json')['normalExecutableSHA']
 observed=read(E/'visual-observations.json')
 assert observed['passed'] and observed['directlyInspected'] and observed['sha256']==identity
 images=[];times={};native=[];rejected=[]
 for h in (720,1080):
  receipt=O/f'client{h}.json';r=read(receipt)
  assert r['passed'] and r['pid'] is None and r['sha256']==identity
  out=Path(r['output']);p=out/'phase-108.json';m=read(p)['presentationMetrics'];metrics(m)
  native.append(dict(path=str(p),sha256=sha(p),nativeQuery=m['checks']['foundationQueryHit'],actualArrival=m['checks']['sameRouteArrived']))
  times[str(h)]={}
  for s in m['samples']:
   img=out/s['file'];images.append(dict(height=h,state=img.stem,path=str(img),sha256=sha(img),sourceReceipt=str(receipt)))
   values=s['frameDeltasMs'];times[str(h)][img.stem]=dict(samples=len(values),medianMs=statistics.median(values),maxMs=max(values))
  # Reuse the actual receipt to verify the four realistic errors this observer
  # protects against, without another client run.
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
 for name in ('frozen-adoption.json','geometry-dbebc1ed/geometry.json','native-verification.json'):
  p=E/name;assert read(p)['passed'];cpu.append(dict(path=str(p),sha256=sha(p)))
 write(O/'cpu.json',dict(passed=True,sourceHashes=plan['sourceHashes'],evidence=cpu,currentOrdinaryNative=native,personalSaveAccessed=False))
 write(O/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],rejected=rejected,basis='Mutations of current ordinary receipts; no extra game runs'))
 write(O/'visual-review.json',dict(observed,images=images,frameTiming=times))
 checks={}
 for name,kind in plan['requiredChecks'].items():
  p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
  checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
 write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
 write(O/'acceptance-verified.json',acceptance.verify(O,577))
 write(E/'originals-for-claude.json',dict(task='MAIN577',ordinaryClient=True,sha256=identity,syntheticSave=True,
  images=images,visualReview=str(E/'visual-observations.json'),
  camera='Actual hub-to-mine trip; ordinary orbit controls at 700m approach and 160m berth. Old/new mesh swapped only during held, same-pose pairs. No forward-cockpit benefit claimed.'))
 print('Surface acceptance bound to current ordinary images.')

def promote():
 assert read(O/'acceptance-verified.json')['passed']
 baseline=read(E/'assembly-source.json');dest=Path(baseline['path']);assert sha(dest)==baseline['sha256']
 back=E/'production-before/assembly.json';assert not back.exists();back.parent.mkdir(parents=True);back.write_bytes(dest.read_bytes())
 made=[]
 for rel,h in read(E/'native-r1/assets.json')['assets'].items():
  p=L/rel;src=L/'Automation/Work/Release382Assets'/rel
  assert not p.exists() and sha(src)==h
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(src.read_bytes());made.append(dict(path=rel,sha256=sha(p)))
 dest.write_bytes((E/'assembly-candidate.json').read_bytes())
 write(E/'production-install.json',dict(installed=True,files=made,assembly=dict(path=str(dest),sha256=sha(dest),rollback=str(back)),
  personalSaveAccessed=False,authorPackagesChanged=False))
 print('Five accepted private assets installed; one row replaced with rollback retained.')

def desktop():
 previous=L/'Automation/Evidence/Foundation574/desktop-installation.json';r=read(previous)
 assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
 assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
 r.update(version=577,revision='',executableSha256=identity,programReceipt=str(O/'installed.json'),
  priorReceipt=str(previous),buildRoot=str(L/'Builds/Wayfarer-Playable-577/Windows'),
  programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
 write(E/'desktop-installation.json',r)
 print('Desktop MAIN577 verified; shortcut and original save arguments unchanged.')

if __name__=='__main__':{'review':review,'promote':promote,'desktop':desktop}[sys.argv[1]]()

"""Bind inspected images to the ordinary client; no implicit visual approval."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464';O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
from Vessel464.capture import SHOTS
def review():
 note=read(E/'visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
 assert note['passed'] and note['sha256']==identity and note['directlyInspected']
 images=[]
 for h in (720,1080):
  receipt=O/f'vessel{h}.json';r=read(receipt);assert r['passed'] and r['pid'] is None and r['sha256']==identity
  for names in SHOTS.values():
   for name in names:
    p=Path(r['output'])/(name+'.png');assert note['images'][str(p)]==sha(p)
    images.append(dict(height=h,state=name,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
 assert len(images)==len(note['images'])
 write(O/'visual-review.json',dict(note,images=images))
 write(E/'originals-for-claude.json',dict(task='MAIN464',sha256=identity,images=images,ordinaryClient=True))
 p=read(O/'acceptance-plan.json');checks={}
 for name,kind in p['requiredChecks'].items():
  target=O/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
  if kind=='client':
   target=O/f'vessel{720 if name.endswith("720") else 1080}.json';flags+=['/crossProcessFreight']
   key={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}.get(name)
   if key:flags.append('/'+key)
  checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=flags)
 write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
 write(O/'acceptance-verified.json',acceptance.verify(O,464))
 print('MAIN464 ordinary client accepted.')
def desktop():
 installed=read(O/'installed.json');assert installed['installed'] and installed['version']==464
 prior=L/'Automation/Evidence/Manufacturing448/desktop-installation.json';r=read(prior)
 assert sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
 for link in r['links']:assert sha(Path(link['path']))==link['sha256']
 r.update(version=464,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
 write(E/'desktop-installation.json',r);print('Desktop464 verified; shortcut and save arguments retained.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()

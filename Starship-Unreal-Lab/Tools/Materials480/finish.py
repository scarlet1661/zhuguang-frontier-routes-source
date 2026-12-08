"""Review actual normal originals before publishing by the existing program whitelist."""
import ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Materials480';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
from Materials480.normal_capture import SHOTS
def review():
 note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
 assert note['passed'] and note['sha256']==identity and note['directlyInspected']
 images=[]
 for h in (720,1080):
  receipt=O/f'materials{h}.json';r=read(receipt)
  assert r['passed'] and r['pid'] is None and r['sha256']==identity and not r['testOnly']
  for name in SHOTS[108]:
   p=Path(r['output'])/(name+'.png');assert note['images'][str(p)]==sha(p)
   images.append(dict(height=h,state=name,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
 assert len(images)==len(note['images'])==4
 write(O/'visual-review.json',dict(note,images=images));checks={}
 for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
  p=O/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
  if kind=='client':
   p=O/f'materials{720 if name.endswith("720") else 1080}.json';flags+=['/installedAssets']
   if name=='normal-entry':flags+=['/normalEntry']
  checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=flags)
 write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
 write(O/'acceptance-verified.json',acceptance.verify(O,480))
 write(E/'originals-for-claude.json',dict(task='MAIN480',ordinaryClient=True,sha256=identity,images=images))
def install():
 from UI298 import release
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 prior=L/'Automation/Evidence/Plume479/normal-r1/installed.json';assert read(prior)['installed']
 release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-480-r1';client=release.playable
 assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
 client.OUT,client.DEST,client.paths,client.OLD=O,release.DEST,release.paths,prior
 client.install(479,480)
 p=L/'Automation/Evidence/Plume479/desktop-installation.json';r=read(p)
 assert sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
 for link in r['links']:assert sha(Path(link['path']))==link['sha256']
 r.update(version=480,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(p),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
 write(E/'desktop-installation.json',r)
if __name__=='__main__':{'review':review,'install':install}[sys.argv[1]]()

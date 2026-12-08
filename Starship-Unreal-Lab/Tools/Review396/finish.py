"""Record an installed, visually reviewed MAIN396 without changing save routing."""
import json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Review396';sys.path.insert(0,str(LAB/'Tools'))
from Workflow import acceptance
from prepare import sha,write,P
def read(p):return json.loads(p.read_bytes())
def ref(p):return dict(path=str(p),sha256=sha(p))
checked=acceptance.verify(E/'normal',396)
installed=read(E/'normal/installed.json');assert installed['installed'] and installed['version']==396
prior=read(LAB/'Automation/Evidence/Review393/desktop-installation.json')
assert all(sha(Path(r['path']))==r['sha256'] for r in prior['links'])
exe=Path(prior['executable']);digest=sha(exe);assert digest==checked['exeSHA256']
write(E/'desktop-installation.json',dict(version=396,programUpdated=True,shortcutChanged=False,personalSaveAccessed=False,
 executable=str(exe),executableSha256=digest,links=prior['links'],shortcutIdentity='exact prior shortcut bytes; target/arguments unchanged'))
images=read(E/'normal/visual-review.json')['images']
write(E/'originals-for-claude.json',dict(task='MAIN396',exeSHA256=digest,images=images,scope='Ordinary Shipping, fixed independent fixture, scripted Slate inputs and accelerated state arrival; not human manual flight.'))
pkg=read(E/'package.json');assert sha(P/'SHA256SUMS.txt')==pkg['manifestSHA'] and all(sha(P/n)==h for n,h in pkg['files'].items())
r=dict(task='MAIN396',accepted=True,unrealVerified=True,gpuVerified=True,installed=True,desktopVersion=396,
 authorPackage=ref(P/'SHA256SUMS.txt'),cpu=ref(E/'cpu.json'),visual=ref(E/'normal/visual-review.json'),
 desktop=ref(E/'desktop-installation.json'),originals=ref(E/'originals-for-claude.json'),ordinaryClientSHA=digest,
 authorBlockingRepairs=[],personalSaveAccessed=False,unityModified=False,frozenPackagesModified=False,
 scope=['full','defend','incoming','damaged','patrol','reserve','escort'],captures=len(images),
 limits=['No unrelated freight/repair/flight replay; rules and saves unchanged.','Scripted rendering, not human handling evaluation.'])
write(E/'review.json',r);write(LAB/'Docs/ArtContracts/ART-UI-12-variants-main396-review.json',r)
print(json.dumps(dict(desktop=396,sha256=digest,originals=len(images)),ensure_ascii=False))

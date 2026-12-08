"""Install only nine previously verified assets; never touch maps or profiles."""
import shutil,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'))
from Tools402 import native,capture
from Session370.capture import read,write,sha
E=native.OUT;HOST=native.HOST
native.identity();native.g.g.idle(LAB);native.g.g.idle(HOST)
for h in (720,1080):
    r=read(E/f'normal/tools{h}.json');assert r['passed'] and r['placementPassed'] and not r['testOnly']
    assert r['sha256']==read(E/'normal/plan.json')['normalExecutableSHA']
assert read(E/'geometry.json')['passed'] and read(E/'native/reload.json')['passed']
files=read(E/'native-assets.json');assert len(files)==9
assert not (LAB/'Content/Tools402').exists()
assert all(sha(HOST/p)==h for p,h in files.items())
for p,h in files.items():
    dst=LAB/p;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(HOST/p,dst);assert sha(dst)==h
write(E/'asset-install.json',dict(installed=True,files=files,previousAssets=None,
    mapChanged=False,personalSaveAccessed=False,rollback='Remove only the nine listed newly-added assets while editor is closed.'))
print('Installed nine accepted assets; no map or save edits.')

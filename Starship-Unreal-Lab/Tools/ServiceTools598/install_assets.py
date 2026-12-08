"""Install only the fifteen reviewed private assets; originals remain rollback."""
import shutil,sys
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools/Surface577'))
from diagnose import module
guard=module('serviceTools598_install_guard',L/'Tools/World279/native.py')
H=L/'Automation/Work/Release382Assets'
guard.idle(L);guard.idle(H)
assert read(E/'normal/acceptance-verified.json')['passed']
assets=read(E/'native/assets.json')['assets'];assert len(assets)==15
assert not (E/'asset-installation.json').exists()
for rel,digest in assets.items():
    assert rel.startswith('Content/Wayfarer/Inspection598/ServiceTools/') and '..' not in rel
    assert sha(H/rel)==digest and not (L/rel).exists()
for rel,digest in assets.items():
    p=L/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(H/rel,p);assert sha(p)==digest
write(E/'asset-installation.json',dict(installed=True,assets=assets,privateOnly=True,existingAssetsOverwritten=False,
    personalSaveAccessed=False,rollback='Revert the WFServiceTools598 selector and remove only these15 new private assets while the editor is closed. Original source assets remain unchanged.'))
print('Installed15 new private assets; originals and personal saves untouched.')

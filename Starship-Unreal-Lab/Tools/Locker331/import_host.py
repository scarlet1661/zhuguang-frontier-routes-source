"""Import only the two GP011 meshes and seven named materials via the fixed headless asset host."""
from pathlib import Path
import os,shutil,importlib.util
here=Path(__file__).resolve().parent
lab=here.parents[1]
spec=importlib.util.spec_from_file_location('guarded_host',here.parent/'World279/native.py')
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
d=lab/'Automation/Evidence/Locker331'
art=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-011-repair-kit-locker-v1/staging-p0'
assert g.sha(art/'SHA256SUMS.txt')=='cd8bafec28d7a4512fdce57fc061a0c00d2e62bb65c6b38d3229d087463a8829'
for line in (art/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    sha,name=line.split(maxsplit=1)
    path=(art/name).resolve()
    assert path.is_relative_to(art) and g.sha(path)==sha
assert g.read(d/'placement.json')['passed']
g.idle(g.HOST)
script=g.HOST/'locker331-import.py'
shutil.copy2(here/'import_assets.py',script)
for phase in ('create','reload'):
    env=dict(os.environ,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1',WF_LOCKER331_PACKAGE=str(art),WF_LOCKER331_OUT=str(d),WF_LOCKER331_PHASE=phase)
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(g.HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(script),*g.FLAGS]
    assert g.hidden(args,g.HOST,env,'assets-'+phase,d)==0,phase
a=g.read(d/'assets-reload.json');assert a==g.read(d/'assets-create.json')
names=set(a)|{s for r in a.values() for s in r['slots']}
assert len(names)==9
dest=lab/'Content/Locker331';dest.mkdir(exist_ok=True)
for name in sorted(names):
    p=g.HOST/'Content/Locker331'/(name+'.uasset');q=dest/p.name
    shutil.copy2(p,q);assert g.sha(p)==g.sha(q)

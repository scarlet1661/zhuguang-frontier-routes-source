"""Edit only a disposable, byte-matched level, then transfer the reopened assets to the project."""
import importlib.util
import os
import shutil
from pathlib import Path

here=Path(__file__).resolve().parent
lab=here.parents[1]
spec=importlib.util.spec_from_file_location('guard',here.parent/'World279/native.py')
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
out=lab/'Automation/Evidence/Inset333'
out.mkdir(parents=True,exist_ok=True)
rel=Path('Content/Wayfarer/Maps/WayfarerPlay.umap')
original=g.read(lab/'Automation/Evidence/Locker331/map-source.json')['sha256']
g.idle(g.HOST)
g.idle(lab)
installed=out/'map-install.json'
previous=g.read(installed)['after'] if installed.exists() else original
assert g.sha(lab/rel)==previous and g.sha(g.HOST/rel)==original
# The serializer must know the same native properties as the installed map.
binrel=Path('Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll')
mapbytes=(g.HOST/rel).read_bytes()
old_dll=(g.HOST/binrel).read_bytes()
try:
    shutil.copyfile(lab/binrel,g.HOST/binrel)
    for phase in ('build','reload'):
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(g.HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(here/'fit.py'),'-EnablePlugins=GeometryScripting',*g.FLAGS]
        env=dict(os.environ,WF_INSET_PHASE=phase,WF_INSET_OUT=str(out),WAYFARER_COMMANDLET='1')
        marker=out/(phase+'-geometry.json')
        marker.unlink(missing_ok=True)
        assert g.hidden(args,g.HOST,env,phase,out)==0 and marker.exists(),phase
    assert g.sha(out/'build-geometry.json')==g.sha(out/'reload-geometry.json')
    from clearance import verify
    verify(out)
    fs=sorted((g.HOST/'Content/Inset333').glob('SM_*.uasset'))
    assert len(fs)==4
    g.idle(lab)
    assert g.sha(lab/rel)==previous
    backup=out/'original-map'/rel.name
    backup.parent.mkdir(exist_ok=True)
    if not backup.exists():shutil.copyfile(lab/rel,backup)
    assert g.sha(backup)==original
    dest=lab/'Content/Inset333'
    dest.mkdir(exist_ok=True)
    for f in fs:shutil.copyfile(f,dest/f.name)
    stage=(lab/rel).with_suffix('.main333.tmp')
    assert not stage.exists()
    shutil.copyfile(g.HOST/rel,stage)
    os.replace(stage,lab/rel)
    g.write(out/'map-install.json',dict(before=original,after=g.sha(lab/rel),backup=str(backup),assets={f.name:g.sha(f) for f in fs}))
finally:
    (g.HOST/rel).write_bytes(mapbytes)
    (g.HOST/binrel).write_bytes(old_dll)

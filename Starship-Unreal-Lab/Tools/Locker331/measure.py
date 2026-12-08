"""Capture read-only native geometry, then check the cabinet and withdrawal against the installed level."""
from pathlib import Path
import importlib.util
import os

here=Path(__file__).resolve().parent
lab=here.parents[1]
spec=importlib.util.spec_from_file_location('native_guard',here.parent/'World279/native.py')
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
out=lab/'Automation/Evidence/Locker331'
out.mkdir(parents=True,exist_ok=True)
level=lab/'Content/Wayfarer/Maps/WayfarerPlay.umap'
h=g.sha(level)
g.idle(lab)
args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(lab/'逐光：边境航线.uproject'),'-run=pythonscript','-script='+str(here/'map_surfaces.py'),*g.FLAGS]
env=dict(os.environ,WF_LOCKER331_OUT=str(out),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
assert g.hidden(args,lab,env,'world',out)==0 and (out/'map-tris.json.gz').is_file()
assert g.sha(level)==h
g.write(out/'map-source.json',{'level':'WayfarerPlay','sha256':h,'geometrySha':g.sha(out/'map-tris.json.gz')})

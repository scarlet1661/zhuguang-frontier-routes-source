import ctypes,importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/UI298'),str(L/'Tools/Workflow')]
spec=importlib.util.spec_from_file_location('normal596',L/'Tools/UI298/release.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
ctypes.windll.kernel32.SetErrorMode(0x8003)
r.OUT=L/'Automation/Evidence/Workbay596/normal-r1';r.DEST=L/'Builds/Wayfarer-Playable-596-r1'
if sys.argv[1]=='build':r.build(596)
elif sys.argv[1]=='install':
    prior=L/'Automation/Evidence/Workbay594/normal/installed.json';old=r.read(prior);assert old['installed'] and old['version']==594
    c=r.playable;c.OUT,c.DEST,c.paths,c.OLD=r.OUT,r.DEST,r.paths,prior;c.install(594,596)
else:raise ValueError(sys.argv[1])

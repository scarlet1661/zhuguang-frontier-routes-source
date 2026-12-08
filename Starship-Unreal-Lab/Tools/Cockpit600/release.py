import ctypes,importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/UI298'),str(L/'Tools/Workflow')]
spec=importlib.util.spec_from_file_location('normal600',L/'Tools/UI298/release.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
ctypes.windll.kernel32.SetErrorMode(0x8003)
r.OUT=L/'Automation/Evidence/Cockpit600/normal';r.DEST=L/'Builds/Wayfarer-Playable-600'
if sys.argv[1]=='build':r.build(600)
elif sys.argv[1]=='install':
    prior=L/'Automation/Evidence/ServiceTools598/normal/installed.json';old=r.read(prior);assert old['installed'] and old['version']==598
    c=r.playable;c.OUT,c.DEST,c.paths,c.OLD=r.OUT,r.DEST,r.paths,prior;c.install(598,600)
else:raise ValueError(sys.argv[1])

"""Recompile only the corrected fleet-page caption in the prepared editor host."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Interstellar494 import editor as b
p=L/'Tools/Interstellar494/editor.py';t=p.read_text('utf8')
t=t.replace("E=L/'Automation/Evidence/Interstellar494';OUT=E/'editor'", "E=L/'Automation/Evidence/Haul507';OUT=E/'editor-r1'")
t=t.replace("E/'normal/", "E/'normal-r1/").replace('==494','==507').replace('MAIN494','MAIN507').replace('MAIN483','MAIN505')
t=t.replace('Automation/Evidence/Interstellar492/editor/build-status.json','Automation/Evidence/Haul507/editor/build-status.json').replace("backup=OUT/'prior-492'", "backup=OUT/'prior-507'")
a="integrated=read(E/'source-integration.json')['files']+read(E/'audit-integration.json')['files']\n    assert changed=={x['path'].removeprefix('Plugins/WayfarerRuntime/Source/') for x in integrated if x['path'].startswith('Plugins/WayfarerRuntime/Source/')}"
assert t.count(a)==1
t=t.replace(a,"assert changed=={'WayfarerRuntime/Private/WayfarerShipyard463.inl'}")
exec(compile(t,str(p),'exec'),b.__dict__)
if __name__=='__main__':b.build()

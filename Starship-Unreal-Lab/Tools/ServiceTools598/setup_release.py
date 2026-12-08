"""Reuse MAIN594's release lane with exact new part/material/count identities."""
from prepare import L,E
from pathlib import Path
import ast
D=Path(__file__).parent
def save(n,s):
    p=D/n;assert not p.exists();ast.parse(s);p.write_bytes(s.encode())
def adapt(n):
    return (L/'Tools/Workbay594'/n).read_text('utf8').replace('Workbay594','ServiceTools598').replace('workbay594','serviceTools598').replace('WFWorkbay594','WFServiceTools598').replace('Inspection594/Workbay','Inspection598/ServiceTools').replace('MI_D03_WorkbayB','MI_K0103_ToolSteel')
s=adapt('prepare_release.py').replace("task='MAIN594'","task='MAIN598'").replace('MAIN594','MAIN598').replace('version>=594','version>=598').replace('len(workbay[\'assets\'])==19','len(workbay[\'assets\'])==15')
s=s.replace('15 static rear equipment parts','12 static service tool parts')
s=s.replace('p.get("baseVersion")==594','p.get("baseVersion")==598')
s=s.replace('r.get("baseVersion")==594','r.get("baseVersion")==598')
s=s.replace("a='        if phase==108 and r.get(\"baseVersion\")==592:'", "a='        if phase==108 and r.get(\"baseVersion\")==594:'")
s=s.replace("elif phase==108 and r.get(\"baseVersion\")==592:","elif phase==108 and r.get(\"baseVersion\")==594:")
s=s.replace('if version==594:return','if version==598:return').replace('(594,"ServiceTools598")','(598,"ServiceTools598")')
s=s.replace("'580,581,582,584,586,588,589,591,592) else {125','580,581,582,584,586,588,589,591,592,594) else {125'","'580,581,582,584,586,588,589,591,592,594) else {125','580,581,582,584,586,588,589,591,592,594,598) else {125'")
s=s.replace("baseline='Automation/Evidence/Pump592/normal/static.json'","baseline='Automation/Evidence/Workbay594/normal/static.json'")
start=s.index("scope_review='");end=s.index("')\nassert not q",start)
s=s[:start]+"scope_review='MAIN595 frozen63ae9329: twelve unchanged-position visual tools,36 candidate LODs,4064/2240/960 triangles. Raw36 FBX author checks and native48 source/candidate reads pass, all candidate geometry within original solids, installedP3 clip0.45cm clearance preserved.15 private assets:12 meshes,2 textures,1 MI; parent reused, no new normal map. Existing screen/text/wheel/boards/pump/lights/gameplay/collision/session unchanged. Two normal rear/board views per resolution before/after;720 benefit gate before1080 and desktop.'"+s[end+1:]
s=s.replace("desktop=592","desktop=594").replace('19 private assets','15 private assets')
save('prepare_release.py',s)
save('capture.py',adapt('capture.py'))
save('install_assets.py',adapt('install_assets.py').replace('nineteen','fifteen').replace('==19','==15').replace('these19','these15').replace('Installed19','Installed15'))
save('release.py','''import ctypes,importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/UI298'),str(L/'Tools/Workflow')]
spec=importlib.util.spec_from_file_location('normal598',L/'Tools/UI298/release.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
ctypes.windll.kernel32.SetErrorMode(0x8003)
r.OUT=L/'Automation/Evidence/ServiceTools598/normal';r.DEST=L/'Builds/Wayfarer-Playable-598'
if sys.argv[1]=='build':r.build(598)
elif sys.argv[1]=='install':
    prior=L/'Automation/Evidence/Workbay594/normal/installed.json';old=r.read(prior);assert old['installed'] and old['version']==594
    c=r.playable;c.OUT,c.DEST,c.paths,c.OLD=r.OUT,r.DEST,r.paths,prior;c.install(594,598)
else:raise ValueError(sys.argv[1])
''')
print('Release helper prepared. Validate actual current-source anchors before mutation.')

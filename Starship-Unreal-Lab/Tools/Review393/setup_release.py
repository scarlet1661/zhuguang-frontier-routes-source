"""Reuse the fixed ordinary Shipping acceptance pipeline for MAIN393."""
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;O=H.parent/'Review390'
for name in ('publish.py','queue.py','desktop.ps1','record_editor.py','review.py'):
 t=(O/name).read_text('utf8').replace('390','393')
 t=t.replace('Review389/normal/installed.json','Review390/normal/installed.json').replace('client.install(389,393)','client.install(390,393)')
 t=t.replace('Review389/desktop-installation.json','Review390/desktop-installation.json')
 t=t.replace("'light-paused', 'title-after-light'", "'light-paused', 'light-result', 'title-after-light'")
 t=t.replace("len(mp['samples'])==23","len(mp['samples'])==24")
 t=t.replace('暂停与结果中的姿态/推力动作禁用','暂停中的姿态/推力动作禁用，结果时不再显示动作')
 t=t.replace('动作可用性改变触发旧窗格刷新，','三种紧凑布局按状态刷新，')
 (H/name).write_text(t,'utf8')
p=L/'Tools/Session370/capture.py';t=p.read_text('utf8')
anchor="            (LAB/'Automation/Evidence/Review390/normal').resolve(): (390, 'Review390'),"
if 'Review393/normal' not in t:
 assert anchor in t;t=t.replace(anchor,anchor+"\n            (LAB/'Automation/Evidence/Review393/normal').resolve(): (393, 'Review393'),")
 t=t.replace('normal_version==390 else','normal_version in (390,393) else').replace('version in (388,389,390)','version in (388,389,390,393)');p.write_text(t,'utf8')
p=L/'Tools/Workflow/gpu_queue.py';t=p.read_text('utf8')
if "'input393'" not in t:
 t=t.replace('CLIENT_LANES={',"CLIENT_LANES={\n    'input393':(393,EV/'Review393/normal','../Review393/publish.py','terminal',[114,112]),\n    'flight393':(393,EV/'Review393/normal','../Review393/publish.py','flight',[28,29]),\n    'freight393':(393,EV/'Review393/normal','../Review393/publish.py','flow',[0,1,2,3]),");p.write_text(t,'utf8')
print('MAIN393 ordinary-client release paths prepared')

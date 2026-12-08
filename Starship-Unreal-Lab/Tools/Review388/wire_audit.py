from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
def edit(name,a,b):
 p=LAB/name;s=p.read_text('utf-8-sig');assert s.count(a)==1,(name,a);p.write_text(s.replace(a,b),'utf8')
p='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp'
edit(p,'#include "WayfarerPractice387Audit.inl"','#include "WayfarerPractice387Audit.inl"\n#include "WayfarerPractice388Audit.inl"')
edit(p,'Phase>112','Phase>113')
text=(LAB/p).read_text('utf8');text=text.replace('||Phase==112){','||Phase==112||Phase==113){')
needle='    if(Phase==112){if(auto Result=Practice387'
assert text.count(needle)==1
text=text.replace(needle,'    if(Phase==113){if(auto Result=Practice388(R,*Person)){PresentationMetrics=Result;Check(TEXT("practice motion painting and lifecycle"),B(Result,"passed"));Finish(R);}return;}\n'+needle)
(LAB/p).write_text(text,'utf8')
edit('Tools/Session370/capture.py',"            (LAB/'Automation/Evidence/Review387/normal').resolve(): (387, 'Review387'),","            (LAB/'Automation/Evidence/Review387/normal').resolve(): (387, 'Review387'),\n            (LAB/'Automation/Evidence/Review388/normal').resolve(): (388, 'Review388'),")
edit('Tools/Session370/capture.py','SHOTS.keys()==({112} if normal_version==387','SHOTS.keys()==({112,113} if normal_version==388 else {112} if normal_version==387')
edit('Tools/Workflow/gpu_queue.py','CLIENT_LANES={',"CLIENT_LANES={\n    'motion388':(388,EV/'Review388/normal','../Review388/publish.py','terminal',[113,112]),\n    'flight388':(388,EV/'Review388/normal','../Review388/publish.py','flight',[28,29]),\n    'freight388':(388,EV/'Review388/normal','../Review388/publish.py','flow',[0,1,2,3]),")
edit('Tools/Review388/desktop.ps1','$installed.version -ne 387','$installed.version -ne 388')

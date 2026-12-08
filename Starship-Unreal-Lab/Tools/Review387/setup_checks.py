from pathlib import Path
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def change(p,a,b):
 s=p.read_text('utf8');assert s.count(a)==1,(str(p),a[:60]);p.write_text(s.replace(a,b),'utf8')
v=(LAB/'Tools/Review386/verify.py').read_text('utf8').replace('Review386/native-client','Review387/native-client').replace("Path('native386')","Path('native387')")
v=v.replace("(HERE/'PatrolNative.inl')","(HERE.parent/'Review386/PatrolNative.inl')")
v=v.replace('hud,sales=guards.instrument(hud,sales)', 'hud,sales=guards.instrument(hud,sales)\n hud=trade.one(hud,\'    Map AuditLayout()const{\',(HERE/\'HudNative.inl\').read_text(\'utf8\')+\'\\n    Map AuditLayout()const{\')')
v=v.replace("(HERE.parent/'Review386/PatrolNative.inl').read_text('utf8'))", "(HERE.parent/'Review386/PatrolNative.inl').read_text('utf8')+'\\nSet(Measurements,\"patch387\",Widget->VerifyPatch387());')")
v=v.replace('return dict(r,camera385=c,patrol386=p)','h=report[\'stability\'][\'patch387\'];assert h[\'passed\'],h\n return dict(r,camera385=c,patrol386=p,patch387=h)')
(HERE/'verify.py').write_text(v,'utf8')
p=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp'
change(p,'#include "WayfarerPractice385Audit.inl"','#include "WayfarerPractice385Audit.inl"\n#include "WayfarerPractice387Audit.inl"')
change(p,'Phase>111','Phase>112')
s=p.read_text('utf8').replace('||Phase==111){','||Phase==111||Phase==112){')
s=s.replace('    if(Phase==111){if(auto Result=Practice385', '    if(Phase==112){if(auto Result=Practice387(R,*Person)){PresentationMetrics=Result;Check(TEXT("compact patch HUD controls and campaign preservation"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase==111){if(auto Result=Practice385')
p.write_text(s,'utf8')
pub=(LAB/'Tools/Review386/publish.py').read_text('utf8').replace('Review386','Review387').replace('386','387')
pub=pub.replace('111:', '112:').replace("['practice-depart','practice-damaged','practice-approach','practice-paused','practice-near','practice-arrived','practice-console','practice-locker','practice-return']", "['hud-depart','hud-damaged','hud-balanced','hud-enroute','hud-blocked','hud-permission','hud-console','hud-taken','hud-isolating','hud-isolated','hud-bypass','hud-limited','hud-paused','hud-near','hud-arrived','hud-locker','hud-missed','hud-return']")
pub=pub.replace("metrics['pulsePassed']","metrics['inputPassed']").replace('Review385/normal/installed.json','Review386/normal/installed.json').replace('client.install(385,387)','client.install(386,387)')
(HERE/'publish.py').write_text(pub,'utf8')
(HERE/'desktop.ps1').write_text((LAB/'Tools/Review386/desktop.ps1').read_text('utf8').replace('Review386','Review387').replace('386','387').replace('Review385','Review386'),'utf8')
p=LAB/'Tools/Session370/capture.py'
change(p,"(LAB/'Automation/Evidence/Review386/normal').resolve(): (386, 'Review386'),","(LAB/'Automation/Evidence/Review386/normal').resolve(): (386, 'Review386'),\n            (LAB/'Automation/Evidence/Review387/normal').resolve(): (387, 'Review387'),")
change(p,'({111} if normal_version in (385,386)','({112} if normal_version==387 else {111} if normal_version in (385,386)')
p=LAB/'Tools/Workflow/gpu_queue.py'
change(p,'CLIENT_LANES={',"CLIENT_LANES={\n    'hud387':(387,EV/'Review387/normal','../Review387/publish.py','terminal',[112]),\n    'flight387':(387,EV/'Review387/normal','../Review387/publish.py','flight',[28,29]),\n    'freight387':(387,EV/'Review387/normal','../Review387/publish.py','flow',[0,1,2,3]),")
print('MAIN387 native and ordinary-client verification prepared')

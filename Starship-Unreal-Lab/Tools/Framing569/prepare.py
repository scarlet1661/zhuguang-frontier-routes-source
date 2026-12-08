"""Bounded default-camera experiment, preserving current uncommitted work."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Framing569';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def edit(rel,pairs):
 p=L/rel;raw=p.read_bytes();text=raw.decode('utf-8');old=E/'before'/rel
 assert not old.exists(),old
 for a,b in pairs:
  assert text.count(a)==1,(rel,a)
  text=text.replace(a,b)
 old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes(raw);p.write_bytes(text.encode())

def main():
 assert not O.exists()
 base='Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
 edit(base+'Public/WayfarerCharacter.h',[
  ('// Physical ship frame; no save fields and no changes to K01 defaults.','// Physical ship frame; camera zoom is not stored in campaign data.'),
  ('Distance=3100;','Distance=4300;'),('OrbitArm=3100;','OrbitArm=4300;')])
 edit(base+'Private/WayfarerCharacter.cpp',[('Distance=Root?4210.f:3100.f;','Distance=Root?4210.f:4300.f;')])
 edit(base+'Private/WayfarerFraming539Audit.inl',[
  ('Record("k01Default3100",FMath::IsNearlyEqual(Pilot.OrbitDistance(),3100.f));','Record("k01Default4300",FMath::IsNearlyEqual(Pilot.OrbitDistance(),4300.f));')])
 edit(base+'Private/WayfarerPackageAudit.cpp',[
  ('#include "WayfarerFraming539Audit.inl"','#include "WayfarerFraming539Audit.inl"\n#include "WayfarerFraming569Audit.inl"'),
  ('    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerFraming539")))',
   '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerFraming569"))){if(auto Result=Framing569(R,*Person)){PresentationMetrics=Result;Check(TEXT("K01 framing and existing camera controls"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerFraming539")))')])
 edit('Tools/Session370/capture.py',[
  ('def campaign_flags(version):','def campaign_flags(version):\n    if version==569:return [\'-WayfarerFraming569\']'),
  ('        normal_roots = {','        normal_roots = {\n            (LAB/\'Automation/Evidence/Framing569/normal\').resolve(): (569, \'Framing569\'),'),
  ('558,560,562,564,566,567) else {125','558,560,562,564,566,567,569) else {125'),
  ("        elif phase==108 and r.get('baseVersion')==539:",
   "        elif phase==108 and r.get('baseVersion')==569:\n            from Framing569.check import metrics\n            metrics(p)\n            previous=None\n        elif phase==108 and r.get('baseVersion')==539:")])
 reviewed={base+'Private/WayfarerCharacter.cpp':sha(L/(base+'Private/WayfarerCharacter.cpp')),
           base+'Public/WayfarerCharacter.h':sha(L/(base+'Public/WayfarerCharacter.h'))}
 text='    # MAIN569: only K01 default orbit distance changes; no input, route, collision or save changes.\n'
 text+='    framing569='+repr({k.lower():v for k,v in reviewed.items()})+'\n'
 text+="    if path in framing569 and (LAB/str(name)).is_file() and digest(LAB/str(name))==framing569[path]: return 'navigation'\n"
 edit('Tools/Workflow/plan.py',[("    # MAIN566: private mine skins; original query colliders retained.",text+"    # MAIN566: private mine skins; original query colliders retained.")])
 finalize(reviewed)

def finalize(reviewed):
 import importlib
 importlib.reload(plan)
 base='Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
 paths=list(reviewed)+[base+'Private/'+n for n in ('WayfarerFraming539Audit.inl','WayfarerFraming569Audit.inl','WayfarerPackageAudit.cpp')]
 paths+=['Tools/Session370/capture.py','Tools/Workflow/plan.py']
 paths+=['Tools/Framing569/'+n for n in ('prepare.py','capture.py','check.py')]
 q=plan.create(paths,task='MAIN569',publish=True,baseline=str(L/'Automation/Evidence/Relay567/normal-r2/static.json'),
  surfaces=2,scope_review='Only legacy K01 default orbit radius 31m -> 43m; C03 42.1m, user zoom range, input, orbit easing/collision, routes, assets and saves unchanged. Observer tests bound wheel/pause/view/Home and X/C on a single existing hub -> mine trip. Hold simulation only for approach/berth pairs, four originals per resolution. No economic regression or author-package edits.')
 assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
 write(O/'capture-plan.json',[dict(height=h,state=p+'-'+v) for h in (720,1080) for p in ('approach','berth') for v in ('before','after')])
 block='''## MAIN569 · 等待作者期间改善红隼默认外视取景（Codex，2026-11-15）

用户要求等待结果期间继续有益工作。MAIN567普通进近原图显示红隼横占近整屏；只试默认相机31m→43m，雪鸮42.1m、滚轮范围、手动拖动、Home、碰撞回缩、航路和所有美术不变。此为工程取景调整，不给Claude追加任务，不打断MAIN568原岩/平台制作。

Codex占用Character两源、Framing569观察器及定向封包工具；保留本轮前工作区副本，不重置既有修改。独立合成档普通客户端仅北辰→砾环一段：实际输入绑定核缩放/切视角/暂停/Home与X/C接管；进近/泊位各31m和43m一对，两档共8张，配对时短暂保持模拟姿态。有可见收益才更新桌面，否则撤回此次默认值。个人档不访问，Unity、冻结包、造型/碰撞/照明/玩法保持。

MAIN568目标由用户重新激活；作者工作目录已出现，仍待实际候选/SHA，不重复工具自检或发相同提示词。当前桌面MAIN567，MAIN569尚未构建/实拍/发布。

'''
 for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
  md.insert_before(p,'## MAIN568 ·',block,identity='## MAIN569 ·')
 p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes()
 a='目标blocked（作者候选未到，工程准备已齐）；收到交付继续验收。'
 b='目标active（用户恢复，作者目录已出现；仍待实际候选），工程准备复用；等待期间MAIN569独立改善红隼取景。'
 assert raw.count(a.encode())==1;md.atomic_write(p,raw.replace(a.encode(),b.encode()),expected=raw)
 write(E/'scope.json',dict(task='MAIN569',gameChange=reviewed,baseline='MAIN567 r2',personalSaveAccessed=False,assetsChanged=False))
 print(q['requiredChecks'])
if __name__=='__main__':main()

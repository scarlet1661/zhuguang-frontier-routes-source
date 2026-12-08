"""MAIN385: scope, backup and fixed release helpers for the patch-practice chase camera."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=LAB/'Automation/Evidence/Review385';ART=LAB.parent/'Starship-Interior'
rels=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'+p for p in
 ('WayfarerInterceptor317.inl','WayfarerPackageAudit.cpp','WayfarerPractice385Audit.inl')]
rels+=['Tools/Session370/capture.py','Tools/Workflow/gpu_queue.py']
assert not (OUT/'before.json').exists()
OUT.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,'-B','Tools/Workflow/plan.py',*rels,'--release'],cwd=LAB,check=True)
shutil.copy2(LAB/'Automation/Evidence/Workflow290/current-test-plan.json',OUT/'test-plan.json')
before={}
for rel in rels:
 p=LAB/rel
 if p.exists():
  b=OUT/'backup'/rel;b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,b)
  before[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
(OUT/'before.json').write_text(json.dumps(before,indent=2),'utf8')
section='''## MAIN385 · 抢修演练追尾机位（Codex，2026-11-06）

接续MAIN383实拍：patch演练的斜侧外视让巡逻接应区偏离视轴。本轮仅改patch的外视，采用船体局部后40m、上11m、向前下俯9°、64°FOV；其它演练、正式航行、灯/判定/存档与作者资源不改。检修台/备件柜视图继续优先。UI-12仍由Claude制作，本轮不抢改其布局，当前大HUD遮挡另保留。

先NullRHI检查真实相机/暂停/切视/原会话恢复，再同源普通Shipping两档从受击、配平派工到接应、工位/柜体切换及正常货运/航行。通过后更新桌面；开工无用户游戏，GPU两次约5–6%，图形仍走连续20秒门禁。冻结包、Unity、个人档不访问/修改，无窗口或输入。独占Interceptor317局部相机分支及Review385验收；不改Claude正在工作的UI源。

**给Claude**：继续MAIN383的UI-12完整紧凑HUD与同演练暂停/结果页备用，边界不变，不等本轮相机实拍。工程本轮把patch外视改为沿船头的追尾；旧斜侧图不要当永久背景。本轮原图完成后按路径/SHA替换，不能因机位换了就重做已完成的文案与交互。无绑带/货签/窗柱作者返修，不重渲或重包；N374-01随下次实际UI-11合并。

'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
 t=p.read_text('utf-8-sig');assert '## MAIN385' not in t;i=t.index('## MAIN384')
 p.write_text(t[:i]+section+t[i:],'utf8')
for name in ('publish.py','desktop.ps1'):
 t=(HERE.parent/'Review384'/name).read_text('utf-8-sig').replace('384','385').replace('Review382','Review384').replace('install(382,385)','install(384,385)')
 if name=='publish.py':
  t=t.replace('110: [\'ore-parts-F12\',\'water-food-F12\',\'struts-seat\',\'struts-left\',\'struts-right\',\'struts-upper\']',
   "111: ['practice-depart','practice-damaged','practice-approach','practice-paused','practice-near','practice-arrived','practice-console','practice-locker','practice-return']")
  t=t.replace('six component-scoped secured straps','patch-practice forward chase camera')
 (HERE/name).write_text(t,'utf8')
print(OUT)

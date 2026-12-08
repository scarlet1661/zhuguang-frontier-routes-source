"""Summarize actual MAIN252 native results; never edits frozen art or gameplay data."""
from pathlib import Path
import json,hashlib,importlib.util
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
OUT=LAB/'Automation/Evidence/EncounterPresentation252-20261030'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ev=OUT/'runtime-20261030-222524-d2e3ccc5';status=read(ev/'status.json')
 assert status['state']=='completed' and status['passed'] and status['productionUnchanged'] and status['pid'] is None
 counts={}
 for n in ('client-integration','stellar-client','route-preview','transport-chain','transport-runtime','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226','encounter242','encounter252'):
  r=read(ev/(n+'-verification.json'));assert r['passed'],n
  counts[n]=len(r.get('checks',[]))
 for n in ('build','integration'):
  r=read(ev/(n+'-safety.json'));assert r['samples']>0 and r['windows']==0 and r['endpoints']==0 and r['normalToken']
 module=read(ev/'module-identity.json');assert sha(Path(module['path']))==module['sha256']
 spec=importlib.util.spec_from_file_location('review251',LAB/'Tools/Review-Deliveries251.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 frozen={}
 for key in ('socket','combat'):
  p=v.PACKAGES[key][0];frozen[key]=v.snapshot(p)==v.read(v.OUT/(key+'-before.json'));assert frozen[key]
 receipt=dict(task='MAIN252',passed=True,nativeCpuVerified=True,gpuVerified=False,installed=False,desktopUpdated=False,host=status['host'],evidence=str(ev),module=module,checksByReport=counts,
  sourceFiles={p.name:sha(p) for p in (LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime').rglob('WayfarerEncounterPresentation*') if p.is_file()},
  productionUnchanged=status['productionUnchanged'],protectedFiles=len(read(ev/'production-before.json')),frozenPackagesUnchanged=frozen,personalSaveAccessed=False,
  implemented=['Read-only target planner: physical frustum, unchanged projected centre, partial corner clipping and optional distance label','Known hull masks and unknown visibility hide precise marker without changing sensor state','True off/behind arrows remain on bearing, avoid opaque UI or hide','Compact-navigation query never closes explicit pages or executes navigation','GP008 bounded width/intensity candidates, Enabled always false'],
  limits=['No live encounter authority or GP008 event spawner','No Slate HUD installation; P1 author resources still in progress','GPU lighting/glass/fire and typography await no-player idle gate','No desktop or installed runtime module replacement'],
  testRunnerFix=dict(firstAttempt='runtime-20261030-221939-2ac1056e',reason='LoadMap listens on UDP 7777 when GIsClient is false, regardless of IsServer=false commandlet',evidence='first attempt integration.log LogNet listening on port 7777; engine UnrealEngine.cpp:16564',repair='TGuardValue GIsClient=true for single-player audit lifetime; actual world asserts NM_Standalone and no NetDriver; endpoint guard retained',secondAttempt='completed; zero observed endpoints/windows'))
 write(OUT/'review.json',receipt);write(LAB/'Docs/ArtContracts/ART-COMBAT-01-runtime-main252-review.json',receipt)
 log=ROOT/'Starship-Interior/docs/并行开发.md';t=log.read_text('utf-8-sig')
 start=t.index('## MAIN252 ·');end=t.index('## MAIN251 ·',start)
 done=f'''## MAIN252 · 遭遇呈现原生CPU准备完成（2026-10-30）

- 基线9009399，保留已有工作树，未提交。Claude P1制作目录未改，socket/P0冻结包逐项保持；Tarkov仍运行，未启动GPU。新增WayfarerEncounterPresentation只读目标框/箭头/导航选择和GP008尺寸候选，源码在Unreal工程，正式DLL MAIN238与桌面MAIN233-r2不变，没有启用战斗、绘制HUD或发射特效。
- 原生编译通过；17个MAIN251反例在1080/720等比例视口逐线对照，合计175项含页面/船壳/未知可见性、五种hold、真实屏外箭头、尺寸上限及FCursor不补播。完整地图独立合成档的15份报告通过，原遭遇边界{counts['encounter242']}项保持；实际加载本轮隔离DLL哈希已核。CPU矩形与逻辑不是Slate/GPU或人工手感验收。
- 工具问题及修正：首轮编译成功，网络门禁发现端点后立即停止自有测试；日志确认LoadMap因GIsClient=false开启UDP7777，IsServer=false不足以阻止。只在单机审计生命周期用TGuardValue置client，世界断言无NetDriver/NM_Standalone；第二轮真实端点/窗口/令牌监测通过，未改防火墙/UAC或用户程序。首次失败与原日志保留，不将中断算通过。
- 证据Automation/Evidence/EncounterPresentation252-20261030；运行回执Docs/ArtContracts/ART-COMBAT-01-runtime-main252-review.json。{receipt['protectedFiles']}项工程保护快照一致，个人档未访问、Unity/作者源不动。进程已结束；清理结果记completion.json，仅可再生宿主缓存，保留源/资源/合成档/原始证据。
- 用户中途追加“有真实感、层次的飞行和真实星系准备”，按MAIN253更新总体策划9.1B与WORLD-01契约；不是本轮已经改好非线性飞行或装好星系。Claude先结束COMBAT01 P1，再做星系主要资源，非阻断细节后置。

'''
 log.write_text(t[:start]+done+t[end:],'utf-8')
 print(json.dumps(dict(passed=True,counts=counts,protected=receipt['protectedFiles']),ensure_ascii=False))
if __name__=='__main__':main()

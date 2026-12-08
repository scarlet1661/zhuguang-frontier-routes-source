"""Reserve the existing UI19 design integration; never touch author packages."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Navigation580'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
E.mkdir(parents=True,exist_ok=True)
R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
paths=['Private/WayfarerClientHUD.cpp','Private/WayfarerWorkbench298.inl','Public/WayfarerClientHUD.h','Private/WayfarerPackageAudit.cpp']
for rel in paths:
    p=R/rel; b=E/'before'/rel
    assert not b.exists(),str(b)
    b.parent.mkdir(parents=True,exist_ok=True); b.write_bytes(p.read_bytes())
for name,dest in [('WayfarerNavigationMap.h','Public'),('WayfarerNavigationMap.cpp','Private')]:
    p=R/dest/name; assert not p.exists(); p.write_bytes((L/'Tools/Navigation575'/name).read_bytes())
block='''## MAIN580 · 星图选港与委托快速定位正式接入（Codex，2026-11-16）

用户要求等待作者时做其它已授权工作。本项复用UI19 staging-p0（a444a776）与Navigation575已过16项原生控制器；MAIN579 RockC作者主备继续，不重派、不读写其制作源。F1“航线与船务”从长港口列表改为双星系地图，近邻插图、真实WFStellar坐标；点选仅预览，确认调用现有ChooseDestination，启航仍为单独C/按钮。本港未接及已接未装任务打开F2详情，远程任务定位接单港，已装货定位交付港。

范围仅导航呈现/交互，不改航路规划、航行时长、改航权限、存档格式与美术资源。必要新增风险：取消/双击/按住C不误启航、拒写保留原航线和预览/原位重试/独立档读回、装卸/只读/在途/跨星系守卫，任务定位不自动接单。普通720/1080各拍选择、拒写、任务定位三屏；另在同次客户端检查确认后C启航/X接管，不重跑整趟经济和修理。通过后更新桌面；个人档不访问、Unity/冻结包不动。证据Navigation580，工程源与Tools/Navigation580为本方占用。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN579 · 单块 RockC 的条带材质替换',block,identity='## MAIN580 · 星图选港与委托快速定位正式接入')
print('MAIN580 reserved; four source baselines retained, accepted controller copied verbatim.')

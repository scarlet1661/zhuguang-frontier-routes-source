"""Maintain the existing project plan/checkpoint for the full planetary goal."""
import json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Planet428'
E.mkdir(exist_ok=True,parents=True)
entry='''## MAIN428 · 真实尺度可访问星球开始接入（Codex，2026-11-10，进行中）

用户目标：真实大小的可访问星球、地面殖民地、轨道空间站。不是只增远景球、只交策划或把一个局部港区当完整目标。现装青禾半径6000km、矿月1800km及星系double坐标已存在，近地表实体与连续访问仍缺。

先实现与现有数据同源的行星表面查询、殖民地切平面锚点、轨道站观测时刻与有界近地表网格；随后接全船防穿地/步行碰撞、轨道—大气—地表流式衔接、导航/手动/暂停/重进，最后完整货运与实拍通过后更新桌面和编辑器。旧五港及MAIN425三地点ID、市场、航路签名不任意移动；轨道初期固定现有观测时刻，真实轨道时钟另接，不能把轨道采样函数称已运行的公转。

开发代码 `WayfarerPlanetSurface`、`WayfarerPlanetTerrain` 已建立首版，候选入口仅显式开启，正式配置未启用；原生验证在既有隔离NullRHI宿主、普通令牌、三编译作业上限下执行。当前还不能称可步行星球或完整起降通过。计划：`Planet428/acceptance-plan.json`，连续检查点：`Planet428/work-state.json`。生产仍MAIN425，个人存档、Unity、作者冻结包不动。

Claude检查：WORLD-04目录已出现source-p0/w04_kit.py，尚无冻结staging；不执行其正在编写的脚本、不把源码当交付、不索要重复包。右动力肩沿用MAIN427已通过证据。作者主要/备用任务保持MAIN425/426：完成三处外部灰盒，随后北辰站内一层完整路径；同包航标、复用模块和短导向。工程通过地点局部坐标适配轨道或地表，不要求作者搬动全局天文坐标。

'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    old=p.read_text('utf-8-sig')
    if '## MAIN428 ·' not in old:p.write_text(entry+old,'utf8')
p=LAB/'Docs/总体策划.md';old=p.read_text('utf-8-sig')
old=old.replace('版本：设计草案 1.5。初稿日期：2026-10-24；本次修订：2026-11-10（MAIN426，空间站内部与步行服务空间）。',
    '版本：设计草案 1.6。初稿日期：2026-10-24；本次修订：2026-11-10（MAIN428，真实尺度可访问星球与轨道设施）。',1)
marker='### 4.4 定居点类型与访问边界'
section='''### 4.3B 真实尺度星球与轨道设施（MAIN428 当前目标）

用户已将可访问完整天体提升为当前开发目标。本节覆盖下方旧首版/长期条目对“完整可着陆行星表面”的暂缓安排；大型城市街区、复杂天气和N体模拟仍不自动开工。

首批覆盖青禾农业行星和石脊矿月，采用已存在的6000km、1800km参考半径，不把天体缩成几公里场景。每颗天体共享双精度中心、半径、地表高度与地平线；近区按需生成/加载真正具有深度与接触的地表，远区保留同尺度角直径表示，避免全星球高精度网格常驻。殖民地使用天体表面锚点与局部向上方向，沿用现有产业港区和货运流程，不把地面殖民地悬空在太空。

启明与麦穗归农业天体轨道；远望、北辰和中继保留现有星系位置，先定义绕主恒星的轨道观测时刻。砾环是采掘区，不能冒充有营业大厅的普通轨道站。首阶段轨道设施固定在同一历元以保留旧航路；公转、自转只有接入一致的游戏时钟、保存与到达预测后才启用，不为外观擅自改变在途目的地。

实施顺序：同源天体/殖民地/轨道数据与近地表网格 → 表面和整船接触、局部坐标/加载衔接 → 两颗天体各走轨道站至殖民地再返回的完整航次 → 手动接管、暂停、拒写和重进 → 普通客户端实拍与桌面/编辑器更新。站内空间按4.3A并行制作，资源放在地点局部厘米坐标，工程负责天文定位，不要求Claude重建现有站体。

收口必须有实际客户端证据：从轨道能看到对应天体与殖民地所在方向；下降时地平线、大气和地面尺度连续；地表可接触/访问，能完成登船和交付；返轨不穿星体；保存重进不丢坐标、货物或合同。仅几何测试、轨道函数或静态预览通过不算目标完成。

'''
if '### 4.3B ' not in old:old=old.replace(marker,section+marker,1)
p.write_text(old,'utf8')
state=dict(task='MAIN428',goal='真实大小可访问星球、地表殖民地、轨道空间站',status='in_progress',
    desktopVersion=425,editorVersion=425,authorProgress='WORLD04 source only, no frozen package',
    implemented=['native planetary sampling','colony tangent foundations','fixed-epoch station orbit descriptors','bounded spherical near-surface mesh','explicit isolated runtime candidate'],
    remaining=['native compile/check','physical surface and hull contact','near/far rendering and atmosphere continuity','manual/navigation and save resume','full two-body freight journey','GPU review','normal release and desktop/editor update'],
    gpuVerified=False,installed=False,personalSaveAccessed=False)
(E/'work-state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n','utf8')
print('MAIN428 recorded in existing plan and shared log; goal remains in progress.')

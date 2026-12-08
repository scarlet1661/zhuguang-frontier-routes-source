"""Update the existing MAIN480 block without changing historical shared text."""
from pathlib import Path
import sys
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Materials480'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
start='## MAIN480 · 雪鸮材质实拍续验（Codex，2026-11-12）'
end='## MAIN479 · 雪鸮双尾焰普通客户端接入（Codex，2026-11-12）'
block=start+'''

实际增量：P7已完成MAIN479同源隔离720p/1080p前斜、后斜、货门换前/换后，共12张原图并逐张审阅，灰蓝船首/尾段、浅灰冷藏段、深色动力层次有明确收益。货门掉漆近景偏碎，列非阻断观察，不借此重复重包。原生几何/法线/槽位/UV/无碰撞及cook身份复用Vessel471；正式工程新增11个私有资产，bindings只改3条mesh path，其余数据逐项相同。正按MAIN394局部visual计划封包MAIN480，只补普通客户端正常载入与两档各2张整船图，通过才更新桌面；当前桌面仍MAIN479。

旧采集失败已定位：隐藏红隼机构在两帧间移动约1cm，未到材质替换。隔离r1静态比较暂冻AWayfarerMechanisms/World各自Tick，记录原值并恢复；不放宽组件/存档保护，未改正式机构。r1两档检查与恢复通过，旧失败/原图保留。证据Materials480/r1，P7审阅exterior-visual-review.json。

P8实拍未通过：720p通道基线和候选均近黑，不能判断材质收益；驾驶座屏面共享绑定不变。InitializeVesselInstruments只建屏面，FScene::Build只建网格/接触体，当前C03没有对应的舱内灯布置；不擅改曝光/共享天光凑通过。不重复1080p黑图，不安装P8。证据Materials480/interior/shipping/720与interior-visual-review.json。P9不导入，P10已在MAIN479发布。个人存档/Unity/冻结包不读写，所有图形运行持续低GPU、普通权限、零窗口/OS输入。

给Claude（已在聊天先告知）：主任务为C03完整舱内照明布置，按ART-SHIP-C03-cabin-lighting-main480.json。围绕检修通道、制冷柜操作面、登船入口、驾驶台，优先复用已安装灯具，交船体厘米灯位/方向/照亮对象/安装处/复用路径与SHA的JSON和两张简单布置图；不造新模型，不改冻结几何/材质/曝光/碰撞，不做长片，强度由工程实机校准。备用只读审P7两档door-after正常近距掉漆尺度，给一份最小建议，未收到明确返修不改P7/不重包。N374-01仍随下一次实际UI-11交付。主项缺复用来源则先列缺口，不猜灯具，不做重复样板。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 md.replace_section(p,start,end,block)
images={}
for sub in ('r1/shipping/720','r1/shipping/1080','interior/shipping/720'):
 for n,h in read(E/sub/'originals.json').items():images[str(E/sub/n)]=h
write(E/'isolated-originals-for-claude.json',dict(task='MAIN480',testOnly=True,ordinaryClient=False,images=images,
 limits='Fixed isolated before/after; P8 aisle too dark, not approved. P7 ordinary publication pending.'))
write(L/'Docs/ArtContracts/ART-SHIP-C03-cabin-lighting-main480.json',dict(task='MAIN480',authorTask='C03 cabin illumination layout',
 goal='Current runtime aisle cannot show the already delivered P8 material. Provide one complete reusable lighting layout for engineering calibration.',
 basePackages=['candidate-p7-exterior-material','candidate-p8-interior-material','candidate-p5-window-liner','staging-p0'],
 sourceRoot=str(L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'),
 runtimeBindings=dict(path=str(L/'Content/Vessels/C03/bindings.json'),sha256=sha(L/'Content/Vessels/C03/bindings.json')),
 originals=dict(path=str(E/'isolated-originals-for-claude.json'),sha256=sha(E/'isolated-originals-for-claude.json')),
 scope=['starboard maintenance aisle','two cooling service panels','boarding/airlock threshold','cockpit access and instrument surround'],
 reuse='First locate installed K01 fixture meshes from import/source maps; exact existing paths and hashes. If no appropriate reusable fixture exists, report that gap before modelling.',
 fields=['id','parentPart','positionUECm','directionUE','lightingTarget','fixturePath','fixtureSHA256','mountingSurface','clearanceNotes'],
 constraints=['Use canonical ship cm +X forward +Y starboard +Z up.', 'Preserve all frozen geometry, silhouette, contacts, mechanisms, material/textures and screen faces.',
 'No direct lamp facing pilot or covering instrument/windshield view.', 'No default bloom/emissive or exposure change; proposed distribution only, engine owns intensity/calibration.',
 'Do not modify Unreal, Unity or saves. No long rendering sequence.'],
 minimumDelivery=['lighting-layout.json','source-map.json','two simple placement diagrams','README limits and clearance list'],
 acceptance=['Every light has one actual mounting surface and a clear service/aisle target.', 'No physical fixture enters player/robot/cargo or mechanical swept volumes.',
 'Source identities exact; no assertion of real brightness without Unreal evidence.'],
 stop=['One complete layout, at most two targeted revisions.', 'Missing physical source or clearance data: identify exact missing dependency, do not invent.',
 'Delete only reproducible temporary renders after delivery; retain editable source, frozen packages and unique evidence.'],
 backup='Read-only review of P7 door edge wear in the two native door-after images; one bounded recommendation, no resource changes or repack.'))
print('MAIN480 progress and actionable lighting contract recorded.')

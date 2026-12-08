"""Record this frozen handoff once; preserve the shared MAIN428 ongoing goal."""
import json,hashlib,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Planet428'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0'
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from handoff import verify
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
identity='60032a626d18b4cb6427f15b21463e6d45a998d03e8414a2ee488dac951fd007'
entries=verify(P,identity)
n=json.loads((E/'world04-native/receipt.json').read_bytes())
assert n['passed'] and len(n['rows'])==29
review=dict(task='MAIN428',package=str(P),packageSHA256=identity,files=len(entries)+1,
    cpuChecks=dict(passed=27,total=27,readOnlyRerun=True,authorReport=str(P/'data/check.json'),authorReportSHA256=sha(P/'data/check.json')),
    native=dict(passed=True,meshes=29,reopened=True,maxCornerErrorCm=max(r['maxCornerErrorCm'] for r in n['rows']),
        receipt=str(E/'world04-native/receipt.json'),sha256=sha(E/'world04-native/receipt.json')),
    previewReview=dict(scope='six author CPU greybox views, not game screenshots',
        result='三处在进场与总览下职责轮廓可分；灰盒预算通过，不评价最终材质质量。',
        files={str(p):sha(p) for p in sorted((P/'frames').glob('*.png'))}),
    authorBlockers=[],engineeringPending=[
        'Native meshes require +90 degree local yaw before the author instance basis; bind materials by imported slot name, not index. Unused slots are removed by importer.',
        'Reuse exactly WORLD02 LOD2 pieces for the stated budget; no hidden LOD0 upgrade.',
        'Generate bounded collision and test the full ship route, mechanisms and boarding. Native imported pieces intentionally have no collision.',
        'silent_relay/reuse05 overhang begins at 14751.3cm above the dock: test actual departures and free ascent before installation.',
        'Two-resolution normal game visual acceptance and release remain pending.'],
    unrealVerified=True,gpuVerified=False,installed=False,
    flagsScope='Engineering receipt only. Author manifest is immutable and still has three false flags.',
    nextMain='WORLD05 MAIN426 北辰一层站内完整灰盒',backup='同包门墙窗柜台复用索引与出口/服务/补给短导向')
(E/'world04-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n','utf8')
(LAB/'Docs/ArtContracts/ART-WORLD-04-outer-belt-main428-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n','utf8')
prompt='''先读 ArtRequests MAIN428、文案必读、MAIN426 站内契约与 ART-WORLD-04-outer-belt-main428-review.json。
WORLD04 staging-p0（60032a62…）已完成清单、只读27项、29件原生导入/重开；无作者阻断返修。保留冻结包，不重渲重包、不增加PBR或LOD。碰撞、整船离港扫掠、正式材质和GPU由Codex接入验收；寂静中继高空悬垂天线暂不凭猜测移动。
主要任务：继续MAIN426的WORLD05北辰补给站内部P0，只做“泊位侧连接通道→气闸→短通廊→服务大厅→回船”的一层完整路径，外壳复用WORLD04。本地厘米坐标、主厅X±1200/Y8500–11600/Z−205–350、连接段X±240/Y6000–8500/Z−205–185，名义地面−165cm由工程适配；主路≥240cm、门洞≥160×240cm、门槛≤2cm。柜台只留交易/委托/补给挂点，观察角对真实停船位；船上F2保留，不加船坞、收费、NPC人群或新操作。≤30k三角、≤4灰槽、0新贴图、最多4张低成本CPU图。交可编辑源、分件FBX、装配与操作点、步行净空、SHA；不要写Unreal/Unity/存档。
备用项：同包整理门/墙/窗/柜台复用和三处短导向（出口、服务、补给），不另出样板包。遇到边界冲突只列具体坐标与问题，继续其余可做区域；不凭猜测改接口、不渲长片、不重复已验外部件。仅清理本次可重建临时物，保留源、冻结包和有效证据。
'''
(E/'claude-prompt.txt').write_text(prompt,'utf8')
old='Claude检查：WORLD-04目录已出现source-p0/w04_kit.py，尚无冻结staging；不执行其正在编写的脚本、不把源码当交付、不索要重复包。右动力肩沿用MAIN427已通过证据。作者主要/备用任务保持MAIN425/426：完成三处外部灰盒，随后北辰站内一层完整路径；同包航标、复用模块和短导向。工程通过地点局部坐标适配轨道或地表，不要求作者搬动全局天文坐标。'
new='''进展：行星实体首版已通过原生几何与物理接触检查，青禾/矿月殖民地基础位于原港坪下25cm，64km局部网格有真实曲率；不能据此称完整星球访问已完成。完整地图起降/货运/接管与恢复继续验证，GPU和发布待验。

Claude WORLD04已交齐并冻结（60032a62…、53文件），只读27/27、29个新FBX原生导入和重开通过。六张CPU图可区分补给/采掘/废站，无作者阻断；这些不是实拍。原生局部Yaw+90后再施作者装配轴，按槽名映射，未使用槽可能被Unreal移除。旧WORLD02严格复用LOD2，寂静中继147.513m高空悬垂需随真实离港路线验净空；碰撞/步行/材质/游戏两档仍待工程。原生差异复测中修正验收器编辑器属性访问、小数分桶误判及未使用槽处理，失败日志保留，不列作者返修。回执Planet428/world04-review.json。

给Claude（已先聊天告知）：无小修，不重渲重包；直接继续MAIN426北辰一层站内完整P0，备用同包门墙窗柜台复用和短导向。保持原包络、30k三角/4灰槽/0新贴图/最多4图；外部灰盒不返工，工程负责天文定位、物理与服务接入。完整提示词Planet428/claude-prompt.txt。右动力肩仍复用MAIN427，不再反复检查。'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    text=p.read_text('utf-8-sig');assert old in text;text=text.replace(old,new,1);p.write_text(text,'utf8')
p=LAB/'Docs/美术资源与优化清单.md';text=p.read_text('utf-8-sig')
marker='## 按当前收益排序的资源清单\n\n'
line='MAIN428：WORLD04三地点外部灰盒60032a62…已交齐，CPU和29件原生导入/重开通过，无作者返修，完整游戏碰撞和GPU待验。下一主要阶段继续WORLD05北辰一层站内P0，备用同包复用模块与短导向；范围不变。回执和提示词见Planet428，不重复外部出包。\n\n'
assert marker in text;p.write_text(text.replace(marker,marker+line,1),'utf8')
p=E/'work-state.json';state=json.loads(p.read_bytes());state['authorProgress']='WORLD04 frozen: CPU 27/27 and 29 native meshes/reopen passed; WORLD05 continues'
state['remaining']=[x for x in state['remaining'] if x!='native compile/check']
state['evidence']={'geometry':'native/20261110-140429-051113/geometry.json','author':'world04-review.json'}
p.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n','utf8')
print('WORLD04 review and continuing WORLD05 scope recorded; full planetary goal still active.')

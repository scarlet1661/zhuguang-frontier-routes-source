"""Give the author a bounded next stage with reusable sources and stop conditions."""
import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review393';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
sources=[S/'Private'/n for n in ['WayfarerClientHUD.cpp','WayfarerPracticeHUD393.inl','WayfarerPracticeHUD387.inl','WayfarerGameRuntime.cpp','WayfarerPursuit.cpp','WayfarerWorkbench298.inl']]
sources+=[S/'Public/WayfarerPursuit.h',S/'Public/WayfarerPracticePresentation.h',S/'Private/WayfarerPracticePresentation.cpp']
d=dict(task='MAIN393',authorTask='NEED-05 remaining practice variants',scope='CPU presentation candidate only',
 profiles={'full':'满载直逃','defend':'满载自卫','incoming':'来弹规避','damaged':'推进受损','patrol':'巡逻接应','reserve':'低电量艉盾','escort':'带盾脱离'},
 runtimeWriteAllowed=False,saveWriteAllowed=False,frozenPackageWriteAllowed=False,
 sourceSnapshot=[ref(p) for p in sources],
 existingTemplates=['light','shield','limp','patch'],
 sourcesOfTruth='Existing legacy branch of WayfarerClientHUD and actual guards in GameRuntime/Pursuit. MAIN392 adapter currently supports only light/shield/limp; do not claim it already binds the seven variants.',
 authorWork='ART-UI-12-patrol-practice-v1/work-legacy-variants',candidate='ART-UI-12-patrol-practice-v1/candidate-variants-p0',
 deliverables=['One reusable interactive template for seven variants and running/paused/result states','Incremental command/field/guard mapping, existing paths and SHA','At most 12 representative difference frames at each resolution; duplicate layouts referenced rather than rerendered','Machine-readable Slate layout changes and unresolved source gaps'],
 limits=['No new command, key, numerical rule, storage field, model, long video or complete redraw of accepted light/shield/limp/patch.',
 'No fabricated live screenshot: unsupported variants have no new same-version native captures. Use neutral CPU layout cards or clearly identified historical references.',
 'Reuse one toggle for opposing commands. Do not hide any existing entry. Outcomes override paused; inactive actions disabled or absent according to template.',
 'Only minimum author repairs with concrete runtime evidence precede the main stage. No new package solely to repeat acceptance records.'],
 acceptance=['720p/1080p legibility, no repeated explanations, non-overlapping fixed controls','All existing entries reachable; no action silently executes on hold/double/cancel/reentry','Continuous numerical updates do not require rebuilding layout','No fabricated shield/armor, propulsion, distance, time, ammo or fire-permit data'],
 backup='Within the same package, verify variant switches preserve focus intent, fixed pause/result exits, narrow layout and reduced-motion terminal states. Do not create a separate minor package.',
 stop='If a variant already matches an accepted template, deliver only its field/guard binding. If essential field is absent, list the exact gap and continue the independent variants; never invent it or wait on a long render.')
(L/'Docs/ArtContracts/ART-UI-12-remaining-variants-main393.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
prompt='''先读 ArtRequests MAIN393、《玩家界面文案必读》和《美术资源与优化清单》NEED-05，再读 Docs/ArtContracts/ART-UI-12-remaining-variants-main393.json。

candidate-legacy-p0 保持冻结。先处理本轮回执中实拍证实的阻断项；没有阻断就不返修、不重包。三种旧演练的状态变化映射已有的直接引用，不再重复制作。

主要阶段：把剩余七种现有演练（满载直逃、满载自卫、来弹规避、推进受损、巡逻接应、低电量艉盾、带盾脱离）整理成可接入的紧凑界面候选。复用已经做好的 light/shield/limp/patch 布局和字体颜色，只做差异。当前只读适配器并未接这七种，字段和命令以现装旧分支及实际守卫为准，不推测为已实现。

先按功能归组：full/damaged/patrol 复用轻载；reserve 复用艉盾；escort 复用带伤；defend 保留现有背炮许可/余弹/射界状态，incoming 保留现有来弹/侧推动作。实际启用条件逐条查 GameRuntime.cpp 与 Pursuit.cpp。不要新加进度、倒计时、读数、键位、战斗规则或存档字段。接应区统一命名；进行中只留决策信息，帮助放暂停页，结果优先于暂停。保留全部旧演练入口。

新目录 work-legacy-variants → candidate-variants-p0。最小交付是一份共用可点样板、字段/命令/守卫差异表、Slate 参数；每档最多12张能代表差异的关键帧，已有相同版式直接引用。新机位无原图就用清楚标为CPU设计的中性底板，不改旧实拍数字，不把推导当实测。不渲染长片，不重做接受的四种页面。

备用项：同一交付里核对七种入口的切换、暂停/结果出口同位、取消点击、双击/长按、窄屏及减少动态终态。与主任务一次交付，不另出零碎记录包。缺接口写具体字段和使用位置，继续不依赖它的部分；某类已完全可复用则只交绑定，不制造精修。N374-01继续随下一次实际UI-11交付合并。禁止改Unreal、Unity、存档和冻结包。
'''
(E/'claude-prompt.txt').write_text(prompt,'utf8')
print(str(E/'claude-prompt.txt'))

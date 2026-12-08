import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing446'
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import insert_before
from Session370.capture import write
block='''## MAIN446 · 制造操作入口与模型预览接口（Codex，2026-11-10，隔离进行中）

上轮MAIN445实际完成制造事务/跨进程和UI15可读版CPU验收，不重跑。MAIN441 r4普通客户端及正式Source/Config继续冻结等待GPU准入，桌面/编辑器437保持。本轮只在Tools/Manufacturing446/candidate叠加制造页面：现有F2委托加工内切换工程配件/冷链组件、报价/取消、拒写原位重试、成品安装、专长入口及厂内成本/流水。复用445规则和合成档，仅验新增控制器与呈现字段；主流程/迁移/core证据按输入SHA复用。

用户追加制造三维模型预览：工程用独立PreviewScene、512×384单目标、选择/旋转/缩放触发、拖动最多20Hz，不持续捕获，不改飞船场景/碰撞/存档；无模型明确缺省，不拿泵芯冒充整套。独立成品模型尚缺，预留/Runtime/Manufacturing/SM_ColdChainComponent，GPU画面/实际操作待资源齐全与空闲后验。

给Claude的补充提示词已先在聊天提供：继续MAIN445 UI16完整制造稿，增加可旋转缩放预览区域；先确认冷链设备可复用件，否则另目录只做一套预览组件（≤5000三角、1材质槽、无新贴图、最多两张CPU检视图）。沿K-01工业风格，不定船内挂点/碰撞，不改冻结包。备用仍同包制造成本映射，不派额外样板。UI16当前只有source-p0，未当交齐。N374-01不扩入此轮。

固定已结束CPU宿主按MAIN445同一普通令牌/NullRHI/无窗口流程增量编译，保留原模块、源码与Makefile，结束恢复；不触个人档、Unity或作者冻结包。控件编译与控制器通过不等于Shipping可用；最终结果以本段收口及Manufacturing446/review.json为准。
'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN445 ·',block,identity='## MAIN446 ·')
prompt='''保留MAIN445的制造流程任务，新增可旋转、缩放的模型预览区，报价、失败重试和安装按钮保持可见。
先确认可复用冷链设备资源；若无完整组件，在新source-preview-p0 / candidate-preview-p0目录制作一套仅供制造页预览的冷链组件候选：最多5000三角、1材质槽，复用现有K-01材质，不做新贴图。沿工业风格，结构清楚，不细化螺丝和内部机构。FBX厘米、+X前/+Y右/+Z上，原点在包围盒中心；交可编辑源、包围盒、材质槽与原生材料路径，不自行改轴系导出约定。最多两张CPU检视图，不做视频，不占GPU。
预览仅表示制造对象；不新增船内安装件、不定挂点/碰撞/动画，不改玩法、价格、存档或冻结包。UI16正式稿可先交，预览模型不拖住界面。资源缺失时工程显示“模型暂不可用”；模型路径由工程映射，不依赖作者控制运行时。
Codex负责独立预览场景、旋转缩放、按需捕获与实际客户端验收。预期资源入口 /Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent。若现有组件无法合理复用，先在同目录说明确切缺件，不为了凑预览把泵芯当整套组件。
主项完成后备用仍为制造成本映射：自备配件成本+150转厂内成本，安装后转一次改装投入；不另做账本页或资源。清理只删本轮可再生临时文件，保留源、交付、回退与证据；更新共享日志。'''
E.mkdir(parents=True,exist_ok=True);(E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
write(LAB/'Docs/ArtContracts/ART-UI-16-preview-main446.json',dict(task='MAIN446',extends='ART-UI-16-module-manufacturing-main445.json',installed=False,gpuVerified=False,
    authorPrompt=str(E/'claude-prompt.txt'),asset=dict(path='/Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.SM_ColdChainComponent',available=False,previewOnly=True,trianglesMax=5000,materialSlotsMax=1),
    rendering=dict(width=512,height=384,maxDirtyHz=20,continuousCapture=False,independentScene=True,physics=False,forceResidentMips=False),
    input=['left drag orbit; pitch clamped -70..70','wheel zoom 0.7..2.5; no global input','release returns focus to game; page exit releases scene'],
    gameplay='MAIN445 unchanged; preview never submits a transaction',productionUnchanged=True))
print('MAIN446 registered; author task extends UI16 only.')

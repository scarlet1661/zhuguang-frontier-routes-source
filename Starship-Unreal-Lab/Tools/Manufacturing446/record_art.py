"""Author receipt and next bounded assignment; frozen deliveries remain read-only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing446';C=LAB/'Docs/ArtContracts'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/Workflow')]
from Session370.capture import read,write,sha
import handoff
r=read(E/'art-cpu-review.json');n=read(E/'model-native/geometry-review.json');assert r['passed'] and n['passed']
native=read(E/'native-current.json');samples=Path(native['panelFolder'])
def ref(p):return dict(path=str(p),sha256=sha(p))
decisions={
'D1':dict(decision='Use controller Guard/Reason, not author invented UI guards.',strings=['只读存档无法制造或安装。','搬运车归位后可操作。','请在停靠后操作。']),
'D2':dict(decision='Accept distinct requirements.',start='at least4 U parts; other freight allowed',directAssembly='exact4 U parts only',installation='empty hold and other runtime guards'),
'D3':dict(decision='Installation immediately selects cold_chain and reduces capacity by4 U; owned outlet leads to existing free empty-hold profile switch.'),
'D4':dict(decision='Implemented isolated UI: manufacturingCost in 厂内组件成本; module_start/module_fit named rows, fit cash0 and investment472. Keep processing cost source unchanged.'),
'D5':dict(decision='Manufacturing uses its own transient quote. Repeated failures keep quote and allow original-button retry while context/offer remains valid. No arbitrary one-retry cap; successful operation commits once.'),
'D6':dict(decision='Rule quote rechecks funds. UI controller conservatively invalidates quote on any durable state/navigation context change, including wallet/ledger changes, then requires a fresh quote. Never silently reuse stale displayed balance.'),
'D7':dict(decision='Two market-cycle increments from actual arrival at different ports; native meadow/outbound and haven/return verified. Quantum jump legs do not advance production; author adapter reads remaining, never derives from its own timer.')}
common=dict(task='MAIN446',status='CPU design and isolated native asset accepted; complete-client preview GPU/input pending',blockingAuthorRepairs=[],
 allowedNext='MAIN447 UI16 P2 pure controller snapshot adapter, then cost mapping; no model repaint/re-export or new renders without observed issue.',
 artCPU=ref(E/'art-cpu-review.json'),nativeGeometry=ref(E/'model-native/geometry-review.json'),controller=ref(samples/'panel.json'),decisions=decisions,
 layout=dict(objectAndStateBelowTitle='accepted',previewHint='拖动旋转 · 滚轮缩放',failure='One actionable cause adjacent to button; do not duplicate technical notes.',runtimePlacement='Keep existing factory page columns; exact live Slate size will be verified in next ordinary candidate, not guaranteed by CPU design.'),
 limits=['162x84x100 cm is accepted only for the preview object, not a ship installation envelope.','MI_mat_0028 binding correct; roughness/light/shape appearance not GPU verified.','Author validation flags remain untouched; source and freeze hashes preserved.','No new preview gameplay in installed desktop MAIN441.'])
write(C/'ART-UI-16-main446-review.json',dict(common,packages=r['packages']))
for name,filename in [('candidate-preview-p0','ART-UI-16-preview-model-main446-review.json'),('staging-p1','ART-UI-16-preview-ui-main446-review.json')]:
 p=r['packages'][name];receipt=C/filename
 write(receipt,dict(common,packageSha256sums=p['sha256sums'],package=p['path'],nativeVerified=name=='candidate-preview-p0',gpuVerified=False,installed=False))
 handoff.record(Path(p['path']),p['sha256sums'],receipt=receipt)
prompt='''先读 ArtRequests MAIN446、玩家界面文案必读和 ART-UI-16-main446-review.json。冻结 candidate-preview-p0 / staging-p0 / staging-p1 不动。
主要任务：在 source-p2 / staging-p2 交完整的“工程快照→制造界面”适配器。以 WayfarerManufacturingPanel::Read 输出和本契约的原生样本为准，直接读 owned/active/quoted/phase/parts/inputUnits/fee/arrivals/afterCredits/remaining/job/reason/feedback/action/caption/canAct；缺失字段隐藏，不再复制制造、市场、存档或扣费规则。浏览、报价、制造中、可安装、已拥有、失败共用一个入口，保留模型旋转缩放。保存失败由原按钮重试；不要人为规定第二次失败关闭报价；成功后提交只一次。只有工程快照允许的动作可用。D1–D7按回执，不猜新字段。
预览模型的原生尺寸、槽位、两套UV和法线已通过，不重做模型、不重渲旧图，按路径及SHA复用。实机控件大小、实际MI观感和输入由Codex负责。只为变化的语义做必要检查，旧77/34项不重跑；若旧图需替换，单档最多一张代表图，无长视频。
备用项：将原cost-ownership映射到同一工程快照和既有原生回执，厂内472→一次改装投入，安装现金变化0；只补映射，不新建账本页、不新做美术。主项完成直接交付，无依赖时不要靠重复出包延长工作。N374-01不并入。更新共享日志，用shared_markdown写入；保留全部冻结包、Unity和存档。
'''
(E/'claude-prompt-next.txt').write_bytes(prompt.encode('utf8'))
write(C/'ART-UI-16-adapter-main447.json',dict(task='MAIN447',extends=ref(C/'ART-UI-16-main446-review.json'),scope='Author-only pure presentation bridge. No engine source, rule, model or save changes.',
 controller=ref(LAB/'Tools/Manufacturing446/WayfarerManufacturingPanel.cpp'),header=ref(LAB/'Tools/Manufacturing446/WayfarerManufacturingPanel.h'),
 nativeSamples={p.stem:ref(p) for p in [samples/(n+'.json') for n in ('browse','quote','start-failed','unloading','away','ready','fit-failed','owned')]},
 fields=['owned','active','quoted','canAct','parts','feedback','phase','job','remaining','factoryCost','action','caption','reason','inputUnits','fee','arrivals','afterCredits'],
 missingFieldPolicy='Hide unavailable optional row; never invent amounts, capacity or progress.',sourceVersionPolicy='Exact hashes reference delivery state; newer engineering source must be reconciled explicitly, not silently overwritten.',
 commands=dict(quote='module:quote',confirm='module:confirm',cancel='module:cancel',install='module:install',owned='module:profile'),decisions=decisions,
 mustNotChange=['Frozen packages','Existing ore processing','Model geometry/materials','Dock/cargo/read-only guards','Save schema or event persistence'],
 acceptance=['Pure read-only mapping, no clock or state mutations','Eight native snapshots give the same fields/actions/captions','Repeated write failure has no author retry cap; use fresh input snapshot','Preview input never invokes a manufacturing command'],
 backup='Existing factory-cost mapping only',maxNewImages=2,prompt=ref(E/'claude-prompt-next.txt')))
print('MAIN446 author receipts and MAIN447 bounded adapter contract written.')

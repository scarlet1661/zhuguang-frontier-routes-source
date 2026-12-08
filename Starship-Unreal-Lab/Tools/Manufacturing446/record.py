"""Record exactly the native/controller increment, without publishing an unseen model."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing446'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section
from Workflow import acceptance
c=read(E/'native-current.json');folder=Path(c['folder']);panel=Path(c['panelFolder'])/'panel.json'
assert c['passed'] and c['productionSourceHashes']==sources() and read(panel)['passed']
assert read(folder/'host-restored.json')['passed'] and c['overlay']==read(LAB/'Tools/Manufacturing446/candidate/manifest.json')
# Release was accepted before its same flag was enabled in the editor config.
# Bind the immutable release receipt and the explicit post-install config delta;
# do not regenerate its historical plan against the newly enabled editor.
release=LAB/'Automation/Evidence/Quantum441/normal-r4'
accepted=read(release/'acceptance-verified.json');assert accepted['passed'] and accepted['planSHA256']==sha(release/'acceptance-plan.json')
assert all(sha(Path(p))==h for p,h in accepted['receipts'].items())
cfg=read(LAB/'Automation/Evidence/Quantum441/editor/config-installation.json')
assert sha(Path(cfg['path']))==cfg['sha256'] and sha(Path(cfg['backup']))==cfg['priorSHA256']
assert read(LAB/'Automation/Evidence/Quantum441/desktop-installation.json')['executableSha256']==accepted['exeSHA256']
contract=LAB/'Docs/ArtContracts/ART-UI-16-preview-main446.json';a=read(contract)
a['rendering'].update(retainedScenesMax=1,closeBehavior='Suspend capture, detach and release render target; retain one non-ticking scene until HUD destruction to avoid per-tab full GC.',continuousCapture=False)
a['nativeControllerVerified']=True;a['compiled']=True;a['realWidgetInputVerified']=False
write(contract,a)
def ref(p):return dict(path=str(p),sha256=sha(p))
write(E/'pending-captures.json',dict(task='MAIN446',installed=False,requirements=['Merge accepted native model from model-native/asset.json and binding into isolated ordinary candidate','Merged ordinary-client candidate, independent save, GPU idle gate'],
    eachResolution=[720,1080],representatives=['Quote with model at default orbit; cost and confirm visible','Ready installation with rotated/zoomed model; no crop or stretched aspect','Write refusal: quote retained and one retry; reopen shows owned configuration'],
    interactiveChecks=['Rotate/wheel affects only preview, not flying camera or purchase','Open/close/resize repeatedly: no stale render target or continuous capture','Pause/reduced motion: no idle spin; page exit releases target','Use existing double-click/held Enter handling; successful action cannot repeat'],noFakeImages=True))
clean=read(E/'cleanup.json');gate=read(E/'gpu-gate.json')
write(E/'review.json',dict(task='MAIN446',status='isolated-controller-and-native-model-passed-preview-awaiting-client',native=ref(panel),checks=len(read(panel)['checks']),compileAndRestore=ref(folder/'host-restored.json'),artCPU=ref(E/'art-cpu-review.json'),modelNative=ref(E/'model-native/geometry-review.json'),
    reusedGameplay=ref(LAB/'Automation/Evidence/Manufacturing445/native-current.json'),overlay=c['overlay'],contract=ref(contract),
    implemented=['Existing F2 factory and specialization links, transient quote/cancel/retry, install and owned-state outlet','Real queue/arrival/read-only/material guards from accepted manufacturing rules','Factory cost plus named module ledger rows, no double charge','One separate no-physics 512x384 preview target, bounded orbit/zoom, dirty capture max20Hz and aspect-preserving placement'],
    nativeResults=['Browsing/cancel no writes','Failed start keeps exact state and quote; retry submits once','Stale route context invalidates quote; read-only/missing-material/unload reasons','Off-port remaining work and persisted status','Completed-object failed fit/retry/ownership; repeated fit refused','Ledger start -150, fit basis472 and cash0'],
    limitations=['Cold-chain model imported only into an isolated asset host; not installed in production','Preview rendering, actual Slate inputs/layout and Shipping not verified','Manufacturing production Source/assets unchanged; independent MAIN441 desktop/editor release completed'],
    recovery=dict(receipt=ref(E/'native/20261111-094539-352293/host-restored.json'),description='Tool interruption lost RAM-only finally. Terminal host reset to known production source+fixed commandlet, original binaries/Makefile restored. Exact pre-run source rollback not claimed. Next run stored disk journal before mutation and restored exactly.'),
    gpuGate=gate,gpuVerified=False,installed=False,realWidgetInputVerified=False,personalSaveAccessed=False,backgroundWorkerRunning=False,cleanup=ref(E/'cleanup.json')))
block=f'''## MAIN446 · 制造操作入口与模型预览接口（Codex，2026-11-11，隔离CPU完成）

上轮MAIN445规则和迁移不重验。新增现有F2加工页的工程配件/冷链组件选择、报价/取消/原位重试、成品安装与专长出口，外港保留工单入口；账本新增厂内组件成本和明确制造/安装流水，不二次扣费。Tools/Manufacturing446/candidate为22份隔离源码，制造代码未写正式Source/Config。

新增控制器{len(read(panel)['checks'])}项原生检查通过：原价9200→9050、拒写保留报价和材料、成功再点不重复、换航路清旧报价、只读/缺件/搬运车原因、外港进度、完成安装与重进、472厂内成本转一次投入。复用445相同规则源码、ready合成档和已验事务/迁移/core，不重跑完整往返。实际Slate输入、字体和画面尚未验，不把控制器当实机。

用户追加三维预览已实现可复用控件：独立无物理场景、512×384、左拖旋转/滚轮缩放、只在打开或有输入时捕获、最高20Hz、保持4:3。关闭页释放渲染目标并暂停捕获，最多保留一个静止场景；UE默认销毁PreviewScene会要求全量GC，因此避免每次切页销毁。缺模型时显示“模型暂不可用”。编译通过；真实控件输入和GPU仍待，不存在制造预览实拍。

已在聊天先给Claude完整补充提示词，见Manufacturing446/claude-prompt.txt与ART-UI-16-preview-main446.json：继续UI16完整制造稿，补预览区；先复用合适冷链设备，否则另目录做≤5000三角/1材质槽/无新贴图的预览组件，最多两张CPU图，不定船内安装/碰撞，不拖住先交界面。备用仍成本映射，不追加零碎任务。原包冻结，N374-01保持。

一次编译缺完整纹理头已修。验收通过后工具中断跳过finally：已证实无遗留进程，将隔离宿主恢复为现行生产源码+原固定commandlet，原模块/Makefile按SHA恢复；原先RAM内的逐文件旧源码不可恢复，不声称精确回退，已保留中断源码与经过。随后预览生命周期修正只重编译28.08秒，复用控制器结果；新runner修改前落盘恢复清单，最终精确恢复。个人档完全未访问，Unity/作者包保持。

Claude后续交付31186f32：candidate-preview-p0 5d369013…15文件、staging-p1 1304b5d1…20文件及引用P0 98cbed8d…23文件全部逐文件校验。两张模型CPU图、六张两档玩家样板直接审阅，接受标题下物品/状态行；engine.js/view.js与P0逐字节相同。现有作者11/34/77项按范围引用，不重复跑全套。核验器起初误写旧P0数量20，实际23，未改作者包。

只在既有Release382Assets隔离宿主新增SM_ColdChainComponent并重新打开：1492三角、1槽mat_0028准确绑定现装MI_mat_0028、162×84×100cm、原点中心、无碰撞。逐角点坐标最大误差0.00000763cm，两个UV通道按原生半精度零差，法线最大0.22414°，绕序一致。FBX没有平滑组元数据警告，但实际导入显式法线正确，不要求仅为警告重包。检查器按源ngon而非假设全三角修正，并处理浮点量化边界；没有放宽原数值阈值。材质绑定通过不等于GPU观感通过；资源未写生产。

新增给Claude的完整提示词已先在聊天发出：P2做纯工程快照显示适配器，不再移植规则或自行限制失败重试次数；六状态、原位重试和预览保留，旧图/模型按SHA引用；备用为472成本归属映射，无新页面/模型/长渲染。D1–D7决定和字段映射见ART-UI-16-main446-review.json及ART-UI-16-adapter-main447.json。没有作者模型阻断，冻结包不动。

按正向清单清8个相同模块备份、{clean['bytes']}字节，保留一份回退、源码恢复清单、唯一证据和热缓存。MAIN441 r4本轮已完成四状态×720p/1080p实拍与连续三进程独立货运/恢复；桌面程序和Unreal编辑器均更新441，原快捷方式和个人档参数字节不变，分发包300不变。制造预览尚未安装，下一工程动作是把已验模型和控制器合到独立普通客户端，按pending-captures只验新增制造/预览路径。存档完全未访问，Unity/冻结包未动。
'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN446 ·','## MAIN445 ·',block+'\n')
print('MAIN446 recorded with explicit preview and publication limits.')

"""Close this isolated candidate increment, not the overall game goal or desktop release."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing445'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,atomic_write,crlf
from Workflow import acceptance

c=read(E/'native-current.json');folder=Path(c['folder']);journey=Path(c['journeyFolder']);corrected=Path(c['correctedFolder'])
assert c['passed'] and c['hostRestored'] and c['productionSourceHashes']==sources()
assert c['overlay']==read(LAB/'Tools/Manufacturing445/candidate/manifest.json')
for p in (corrected/'followup.json',corrected/'reopen.json',folder/'save-core.json',folder/'host-restored.json'):
    assert read(p)['passed'],str(p)
core=read(folder/'core-comparison.json');assert all(v['passed'] or v['failures']==v['baselineFailures'] for v in core.values())
old=read(journey/'journey.json');assert sum(x['passed'] for x in old['checks'])==32 and len(old['checks'])==34
assert read(corrected/'reopen.json')['finalState']==read(journey/'installed.json')
acceptance.validate_plan(LAB/'Automation/Evidence/Quantum441/normal-r4',441)
clean=read(E/'cleanup.json');assert len(clean['files'])==8
gate=read(LAB/'Automation/Evidence/Quantum441/terminal-r4/gpu-gate.json')
pending=LAB/'Automation/Evidence/Quantum441/pending-release.json';r=read(pending);r.update(latestGate=gate,lastReview='MAIN445',backgroundWorkerRunning=False);write(pending,r)
ui=LAB/'Docs/ArtContracts/ART-UI-15-destination-overview-main445-review.json';assert read(ui)['cpuReviewPassed']
def ref(p):return dict(path=str(p),sha256=sha(p))
write(E/'review.json',dict(task='MAIN445',status='isolated-native-candidate-passed',
    productionSourceHashes=c['productionSourceHashes'],overlay=c['overlay'],
    native=dict(journey=ref(journey/'journey.json'),reusePassedChecks=32,correctedProbes=ref(corrected/'followup.json'),secondProcess=ref(corrected/'reopen.json'),saveCore=ref(folder/'save-core.json'),sharedCore=ref(folder/'core-comparison.json')),
    actual=dict(creditsBefore=9200,creditsAfterStart=9050,creditsAfterInstall=9050,materialCost=322,fee=150,factoryAndInvestmentCost=472,completedArrivals=2),
    cases=['Atomic start/fit rejection and retry; stale quote/job cannot repeat','Real material unload; two existing route arrivals; free profile switches','Completed component retained for active contract/full hold/other port','One shared ore/module queue; direct 300CR assembly unchanged','Exact legacy envelope24 backup; version27/schema18 opt-in only','Concurrent writer/future rules/tampered ledger protect saved state'],
    ui15=ref(ui),authorContract=ref(LAB/'Docs/ArtContracts/ART-UI-16-module-manufacturing-main445.json'),
    failuresResolved=['Two initial test fixture assumptions corrected: archive envelope versus schema; haven ore stock was zero. Gameplay source unchanged.','Core report filename collision fixed; only core results recollected; compiled identical inputs reused (6.52s build versus169.66s).'],
    limitations=['Not installed: production Source/Config and MAIN441 r4 are unchanged.','Player-facing module selection/UI, Shipping input and real visuals not yet implemented/verified.','150CR and two arrival cycles are prototype balance.','Finite position navigation callback is not physical clearance or manual feel.','Shared freight/transport/mine legacy failures match baseline; not all green.'],
    nextEngineering=['Retain MAIN441 r4 until the idle GPU gate allows its eight real captures and publication.','After baseline release, merge isolated candidate by original SHA guard, add actual UI adapter and evaluate normal-client transactions/visuals.'],
    gpuGate=gate,gpuVerified=False,installed=False,desktopUpdated=False,desktopVersion=437,personalSaveAccessed=False,hostRestored=True,backgroundWorkerRunning=False,
    cleanup=dict(files=8,logicalBytes=clean['bytes'],receipt=ref(E/'cleanup.json'))))

contract=LAB/'Docs/ArtContracts/ART-UI-16-module-manufacturing-main445.json';a=read(contract)
a['nativeCandidateVerified']=True;a['nativeReceipt']=ref(E/'native-current.json')
a['measuredCandidate']['evidence']='Manufacturing445/review.json and linked native receipts; corrected probes, second-process reopen and save-core passed. Synthetic native values, not Shipping.'
write(contract,a)
# Receipt refers to the final author contract identity.
r=read(E/'review.json');r['authorContract']=ref(contract);write(E/'review.json',r)
gpu=gate['gpu']['externalBusyPercent']
block=f'''## MAIN445 · 冷链组件委托制造与UI15可读版（Codex，2026-11-10，隔离CPU完成）

上轮MAIN444经营对照不重跑。用户授权Codex直接处理边界明确的小返修，已写AGENTS；作者冻结包只读，工程短文案/接口由Codex处理。本轮正式Source/Config未改，MAIN441 r4候选输入再次核对一致。GPU收口{gpu}%、无所列用户游戏，未达15%准入，没有启动实拍；桌面/编辑器仍437。

隔离制造候选位于Tools/Manufacturing445/candidate（14份源码及原件SHA清单）：启明4U自营配件+150CR制造冷链组件，两次异港到站后回启明、空舱、无在途委托且搬运车归位安装；与矿料加工共用单工位，原4U+300CR立即装配保留，制造中防重复购买。拥有后沿用免费配置切换。150CR/两航段为待体验值，不改冻结平衡；正式工程和玩家制造页面尚未接入。

实际NullRHI链：独立档9200→9050CR，4U配件成本322转为厂内472，回港安装不再扣款，472只转一次改装投入；真实卸料、麦穗往返两次到站、拒写原位重试、保留成品、两向生产队列互斥、免费切换、二进程退出重进通过。首次确认才schema18/envelope27，原envelope24精确保留。并发写入、未来规则、篡改流水守卫通过。32项原主链证据复用，两处夹具（把状态版本当文件版本；启明无矿料库存）定向纠正通过；不是游戏规则返修。一次汇总脚本同名文件覆盖已修，仅重收核心，复用相同编译输入后构建6.52秒。save-core通过，freight/transport/mine旧失败与基线相同、无新增，不能称全绿。

UI15 P1（6371fba5…，25文件）已只读完整性核对、直接审六张两档图、六个独立取数探针通过。21/18SU字号、可滚动内容与独立主按钮采纳，E443-01/02关闭；124SU默认溢出允许滚动，不缩字/重渲。实际Slate字体/焦点/保护区仍待工程，作者包标记不改。回执ART-UI-15-destination-overview-main445-review.json。

给Claude的完整提示词已先在聊天提供，文件Manufacturing445/claude-prompt.txt。主项按ART-UI-16-module-manufacturing-main445.json做现有F2加工/专长页的一条完整制造交互稿；备用同包厂内成本→一次改装投入映射。缺件/忙碌/外港/未完工/非空舱/只读/拒写与重复输入用同接口，最多六张CPU代表图，无新模型/贴图/长片/GPU。不重做UI15；N374-01仍留下一次实际UI11。作者是否开工以其日志为准。

回执Automation/Evidence/Manufacturing445/review.json记录全部来源与限制。隔离宿主源码、模块、Makefile已恢复，个人档完全未访问，Unity/作者冻结包保持。已按正向清单清8份重复模块备份、262346442字节（约250MiB），保留一个相同回退及全部失败/成功证据和热缓存。测试全部退出，无后台等待。下一工程先恢复MAIN441实拍发布，再按原件SHA整合制造与真实界面；不将本候选称桌面已可玩，长期目标继续。
'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN445 ·','## MAIN444 ·',block+'\n')
p=LAB/'Docs/总体策划.md';raw=p.read_bytes();marker='**MAIN444经营验证补充'.encode()
line='**MAIN445模块制造候选（2026-11-10）**：隔离实现4U配件+150CR/两次异港到站制造冷链组件，空舱回启明安装，沿用永久拥有/免费切换；材料与费用转一次改装投入。原生事务、跨进程及存档检查通过，150CR仍待体验，玩家入口/正式接入/Shipping未完成。见[工程回执](../Automation/Evidence/Manufacturing445/review.json)。正式桌面/编辑器仍437，快速量子441r4待空闲实拍；不据候选宣称制造阶段已交付。\n\n'
if '**MAIN445模块制造候选'.encode() not in raw:
    assert raw.count(marker)==1;at=raw.index(marker);atomic_write(p,raw[:at]+crlf(line)+raw[at:],expected=raw)
print('MAIN445 recorded: native candidate, UI15 CPU acceptance, UI16 author boundary, cleanup; desktop unchanged.')

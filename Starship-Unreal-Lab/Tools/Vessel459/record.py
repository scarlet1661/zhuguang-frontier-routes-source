"""Finalize one bounded state milestone; production C03 remains closed."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;T=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel459'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,insert_before
from Workflow.plan import create
def ref(p):return dict(path=str(p),sha256=sha(p))
current=read(E/'native-current.json');assert current['passed'] and current['productionSourceHashes']==sources()
n=Path(current['folder']);journey=read(n/'journey-run.json');reopen=read(n/'reopen-run.json')
assert journey['passed'] and reopen['passed'] and read(n/'save-core.json')['passed']
for path,h in current['inputs']['candidate'].items():assert sha(T/path)==h,path
for path,h in current['inputs']['baseCandidate'].items():assert sha(Path(path))==h,path
core=read(n/'core-comparison.json')
assert all(r['passed'] or r['failures']==r['baselineFailures'] for r in core.values())
known=sum(len(r['failures']) for r in core.values());assert known==12
safety=[]
for folder in sorted((E/'native').iterdir()):
    assert read(folder/'host-restored.json')['passed']
    for p in folder.glob('*-safety.json'):
        r=read(p);assert r['windows']==r['endpoints']==0
        safety.append(dict(evidence=ref(p),exitCode=r['exitCode']))
before=read(n/'before.json');snow=read(n/'snowowl.json');back=read(n/'final.json');end=read(n/'reopened.json')
cleanup=read(E/'cleanup.json');cockpit=read(E/'cockpit-registration.json')
current.update(hostRestored=True,noBackgroundTests=True,coreAllPassed=False,knownBaselineFailureCount=known)
write(E/'native-current.json',current)
review=dict(task='MAIN459',status='isolated native vessel handover transaction accepted; not playable client release',
    current=ref(E/'native-current.json'),journey=ref(n/'journey-run.json'),reopen=ref(n/'reopen-run.json'),saveCore=ref(n/'save-core.json'),
    coreComparison=ref(n/'core-comparison.json'),coreAllPassed=False,knownBaselineFailures=known,newCoreFailures=0,
    inputs=ref(n/'input-hashes.json'),seed=ref(n/'seed-reference.json'),
    checks=[r['name'] for r in journey['checks']+reopen['checks']],
    behavior=['Docked empty hold, same-port owned vessel only; active contract/cargo/service/issued spare block handover',
        'Equipment ledger epochs belong to the selected vessel; old untagged equipment stays on K01',
        'Park original ship supplies and drive damage; new C03 explicit empty cabinets prevent old voyage inventory flag from becoming invalid',
        'Wallet, company ledger and crew employment remain shared; switching is zero-cost and does not repair ships',
        'First successful switch uses schema20 envelope29 and archives exact old bytes; rejected writer leaves old ship unchanged',
        'Stale damage/contract quotes, duplicate target, concurrent writer and forged/future records are rejected or protected'],
    fixture=dict(personal=False,source='Shipbuilding450 owned.json',synthetic='Right drive 67% breach only; inventory and funds prepared by actual existing freight, supply and trade transactions',
        beforeCredits=before['credits'],firstSwitchCredits=snow['credits'],returnCredits=back['credits'],afterFreightCredits=end['credits']),
    fixedIssues=['Stale generated headers and native geometry object files after prior host overlays; force UHT and invalidate the known old source set, then reuse successful unchanged compile',
        'Initial harness combined equipment setup hid insufficient cash/stock; attempted opening-balance injection correctly failed ledger validation. Final harness uses real freight earnings and stocks transported from relay, never edits production economy rules',
        'New vessel empty supplies object lost pump ownership marker while retained voyage referred to inventory mode. New ships now initialize explicit zero cabinets; prior writer-refusal test strengthened to prove the writer was reached'],
    cockpitRegistration=ref(E/'cockpit-registration.json'),authorContract=ref(LAB/'Docs/ArtContracts/ART-SHIP-C03-windshield-main459.json'),
    images=read(E/'figures/index.json'),safety=safety,cleanup=ref(E/'cleanup.json'),cleanupBytes=int(cleanup['bytes']),
    installed=False,gpuVerified=False,playableShip=False,actorSwapTested=False,desktop=448,editor=448,
    personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,productionSourceUnchanged=True,hostRestored=True,noBackgroundTests=True,
    pending=['Actual C03 vessel actor replacement, cargo/robot composition and cockpit widgets','Ordinary client migration/selection/boarding/flight and GPU review before release','Known 12 baseline core failures remain separately unresolved; comparison is not a fully green core'])
write(E/'review.json',review)
write(LAB/'Docs/ArtContracts/ART-SHIP-C03-handover-main459-review.json',review)
block=f'''## MAIN459 · 雪鸮停靠换船与船况归属（Codex，2026-11-11，隔离事务通过）

复用MAIN450造船、MAIN455–458机构/港口/机器人结果，不重验旧资产。Tools/Vessel459候选接停靠空舱、同港自有船切换；委托/装卸/维修/已领备件时拒绝。升级与专长按账本切船区间归属，备件和推进损伤留在原船；钱包、地区与雇佣仍属玩家。首次成功才schema20/envelope29，旧文件逐字节留档。C03仍Playable=false，改装/组件装配关闭，32U只沿四货位物理容量。

原生独立档通过：换船只提交一次，拒写确实到达写入器且状态/原文件不变；重试、换回、跨进程重开恢复升级/备件/损伤；过期报价、并发写入、伪造与未来规则受保护。新进程以C03状态完成原航行、接单/装货/交付/结算后换回K01。此处是运行时状态与事务，不含C03模型换装/实际登船/驾驶画面。原船28U、抢修包1/泵芯1、右推67%；雪鸮32U、初始备件0、右推100%。换船前后1027CR，雪鸮单独买包后890CR，不借换船修船或复制物资。

修复新船空库存缺少泵芯柜字段、与旧航次库存模式不一致的问题：新船明确初始化0件，旧船按原值停存。初期夹具资金/港存不足，以及直接改opening被账本拒绝的失败保留；最终用实际一趟货运赚取1130CR，远望购件并运2U回启明售出准备库存，未改正式价格、补货或存档校验。旧宿主生成头/目标文件混用导致的两次编译失败已修，后续同源编译复用。

本轮换船专项、跨进程与存档核心通过；完整原生回归仍为MAIN450相同12项历史失败、无新增，不能写成完整核心全绿。回执Vessel459/review.json与ART-SHIP-C03-handover-main459-review.json。正式源码未改，桌面/编辑器仍448，C03未可玩；下一步为实际船型Actor/仪表/路径组合及普通客户端验证，保留现有可用入口。

Claude的candidate-p3-cockpit-r1（c40711ef…21文件）20条SHA与43复用件通过；主屏X928工程候选投影下沿仅0.25cm，720约2.39px/1080约3.59px，字体与原生视口待验，不改作者标记。新完整提示词已先在聊天给出：MAIN459风挡真实开口，限制在现有玻璃背后Hull/Interior并补内壁，保留玻璃/窗柱/轮廓/屏；≤800新增面、0贴图、最多2CPU图/2次尝试。备用只做登船梯踏步尺寸与干涉可行性，不建模不改碰撞；同包交付。见Vessel459/claude-prompt.txt及windshield-main459契约，不重复派工。

两张附图为原生数据CPU说明图、非游戏实拍。所有测试结束并恢复宿主；无GPU/窗口/键鼠/端点，个人存档未访问，Unity与冻结包保持。已清理{int(cleanup['bytes'])}字节同SHA构建备份，唯一回退与全部失败证据保留。

'''
for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
    s=p.read_text('utf-8-sig');start='## MAIN459 · 雪鸮停靠换船与船况归属';end='## MAIN458 · 雪鸮机器人检修接触适配'
    assert s[s.index(start):s.index(end)].count('\n## ')==0,'Concurrent entry; merge explicitly'
    replace_section(p,start,end,block)
insert_before(LAB/'Docs/总体策划.md','**MAIN458当前状态','''**MAIN459当前状态（2026-11-11）**：C03停靠换船状态事务与跨进程货运/恢复隔离原生通过，升级、备件、推进损伤分船保留。实际模型换装、登船、仪表和普通客户端未完成，正式桌面/编辑器448，C03未可玩。Claude驾驶屏r1已登记，风挡真实开口主任务及踏步可行性备用已派。

''',identity='**MAIN459当前状态')
write(E/'test-plan-final.json',create([p.relative_to(LAB).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN459',test_only=True,impacts=('core','transaction'),scope_review='Vessel identity/schema and ship equipment/supplies/damage transaction only. Native transaction, independent write refusal, restart, actual freight state loop and save core. Full core compared to accepted MAIN450 has unchanged 12 failures; no production or visual approval.'))
print(dict(status=review['status'],desktop=448,cleanupMiB=round(cleanup['bytes']/1048576,2),coreKnownFailures=known))

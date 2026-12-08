import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
E=L/'Automation/Evidence/Interstellar487'
current=read(E/'native-current.json');out=Path(current['folder'])
rows={name:read(out/(name+'-result.json')) for name in ('native','outbound_reopen','return_reopen')}
assert current['passed'] and all(r['passed'] for r in rows.values())
seed=read(Path(read(out/'inputs.json')['seed']['path']));end=read(out/'roundtrip-final.json')
prior=read(L/'Automation/Evidence/Interstellar486/cleanup-provenance.json')
kept={Path(r['retained']).name:r['retained'] for r in prior['files']}
cleanup=[]
for p in (out/'host-rollback').iterdir():
    q=Path(kept[p.name]);assert sha(p)==sha(q)
    cleanup.append(dict(path=str(p),retained=str(q),sha256=sha(p),bytes=p.stat().st_size))
write(E/'cleanup-provenance.json',dict(host=prior['host'],files=cleanup))
s=(L/'Tools/Interstellar486/cleanup.ps1').read_text('utf-8').replace('Interstellar486','Interstellar487').replace('MAIN486','MAIN487').replace('$rows.Count -ne 12','$rows.Count -ne 4')
(Path(__file__).parent/'cleanup.ps1').write_text(s,encoding='utf-8',newline='\n')
review=dict(task='MAIN487',status='isolated-gameplay-navigation-verified',productionEnabled=False,installed=False,gpuVerified=False,
    desktopVersion=483,editorVersion=483,candidateHashes=current['candidateHashes'],
    receipts={k:dict(path=str(out/(k+'-result.json')),sha256=sha(out/(k+'-result.json'))) for k in rows},
    reusedSessionStorage=read(out/'reused-session-storage.json'),
    native=dict(passed=True,checks=sum(len(v['checks']) for v in rows.values()),separateProcesses=3,
        creditsBefore=seed['credits'],creditsAfter=end['credits'],holdBefore=seed['economy']['hold'],holdAfter=end['economy']['hold'],
        marketCycleBefore=seed['economy']['market']['cycle'],marketCycleAfter=end['economy']['market']['cycle'],
        ledgerAddedKinds=[x['kind'] for x in end['economy']['ledger'][len(seed['economy']['ledger']):]],
        commands='Actual Gameplay Travel/Stop/TickNavigation; no OS input',
        clearance='Finite/callback refusal tested; not a physical mesh sweep'),
    admission=dict(userConfirmed='manufacture and install jump core',implemented=False,temporaryTestFlag=True),
    limitations=['No world scene handoff, GPU or ordinary client verification','Jump core and foreign trading not connected yet',
                 'MAIN486 unchanged shared-core/storage reused; its 12 historical failures remain disclosed'],
    productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,newImages=[])
write(E/'review.json',review)
block='''## MAIN487 · 跨星系实际导航适配（Codex，2026-11-12）

上轮分类为实际增量；本轮继续完成Tools/Interstellar487隔离Gameplay/Flight/TransitPresentation适配。用户已选择“制造并安装跃迁核心”，准入方向已确认，不再等待选择。当前隔离导航仍用显式测试开关，下一步沿现有制造链接费用/占位、按船安装及准入，不改个人档。

31项原生检查一次通过，三个独立进程。真实Travel/Stop/TickNavigation完成寂静中继站→工业港→原港：现有局部离港、准备期X取消回港、航道内禁止取消、暂停/面板冻结、重进按C继续、出口拒写留源星系、重试后进近、局部手动接管、净空回调拒绝后C恢复停靠。代表性本星系航线仍通过。余额13125、1U配件及成本141不变，市场19→20→21，新增两笔market_tick，无重复到港。

跨星系不计算两个参考系的直线距离；渲染查询只读已提交场景，未保存出口不提前开放目的地。无实际场景网格/港口装配/普通Shipping/GPU，本轮不称实机可玩。MAIN486的16个候选源逐字节不变，Session/SaveStore与完整原生回归按SHA复用，不重跑；其历史12项核心失败仍保留。回执Interstellar487/review.json。

全部自有测试结束，宿主源/二进制/Makefile已还原，生产源码未变。桌面/编辑器MAIN483。普通权限、3动作低优先级、无GPU/OS窗口/输入，个人档未访问，Unity/冻结包不动。清理仅本轮4个与Cold473逐字节相同的回退文件，按cleanup计划执行；唯一证据、合成档和热缓存保留。本轮无新游戏实拍。

Claude仍按MAIN484完成P15左舷作业灯，无新交付身份，不改派/重复提示词；P14落地证据复用，仅甲板补灯后续拍。阶段4继续，阶段5未开始，长期目标未完成。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(p,'## MAIN487 · 跨星系实际导航适配','## MAIN486 · 跨星系会话与存档隔离接入',block+'\n\n')
p=L/'Docs/总体策划.md';raw=p.read_bytes();text=raw.decode('utf-8')
start=text.index('**MAIN486当前状态');stop=text.index('**MAIN484历史状态',start)
replacement='**MAIN487当前状态（2026-11-12）**：隔离实际导航已完成跨星系往返、途中跨进程恢复与出口拒写重试；同档钱货不变，成功停靠各更新市场一次。用户已确认制造并安装跃迁核心作为准入，下一步接制造/按船安装和异地贸易。物理场景、Shipping/GPU和正式发布未完成，阶段4/5继续。桌面/编辑器MAIN483；P14待P15补灯后甲板实拍。见Interstellar487/review.json。\n\n'
md.atomic_write(p,md.crlf(text[:start]+replacement+text[stop:]),expected=raw)
print('MAIN487 results recorded; exact duplicate cleanup plan prepared')

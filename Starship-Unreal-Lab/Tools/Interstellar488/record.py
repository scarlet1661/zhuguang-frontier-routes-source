import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
E=L/'Automation/Evidence/Interstellar488'
c=read(E/'native-current.json');out=Path(c['folder'])
rows={k:read(out/(k+'-result.json')) for k in ('native','reopen')}
assert c['passed'] and all(r['passed'] for r in rows.values())
before=read(out/'before-manufacture.json');fit=read(out/'installed-core.json');end=read(out/'foreign-docked.json')
job=read(out/'working.json')['economy']['manufacturing']['job']
comp=read(out/'core-comparison.json');storage=read(out/'save-core.json')
kept={Path(r['retained']).name:r['retained'] for r in read(L/'Automation/Evidence/Interstellar487/cleanup-provenance.json')['files']}
cleanup=[]
for folder in sorted((E/'native').iterdir()):
    if not (folder/'host-restored.json').is_file():continue
    assert read(folder/'host-restored.json')['passed']
    for p in (folder/'host-rollback').iterdir():
        q=Path(kept[p.name]);assert sha(p)==sha(q)
        cleanup.append(dict(path=str(p),retained=str(q),sha256=sha(p),bytes=p.stat().st_size))
write(E/'cleanup-provenance.json',dict(host=read(L/'Automation/Evidence/Interstellar487/cleanup-provenance.json')['host'],files=cleanup))
s=(L/'Tools/Interstellar487/cleanup.ps1').read_text('utf-8').replace('Interstellar487','Interstellar488').replace('MAIN487','MAIN488').replace('$rows.Count -ne 4',f'$rows.Count -ne {len(cleanup)}')
(H/'cleanup.ps1').write_text(s,encoding='utf-8',newline='\n')
reused=read(L/'Automation/Evidence/Interstellar487/review.json')
navigation=[]
for p in (H/'candidate').rglob('*'):
    old=L/'Tools/Interstellar487/candidate'/p.relative_to(H/'candidate')
    if p.is_file() and old.is_file() and sha(p)==sha(old):navigation.append(str(p.relative_to(H/'candidate')))
review=dict(task='MAIN488',status='isolated-manufacture-and-admission-verified',installed=False,gpuVerified=False,productionEnabled=False,
    desktopVersion=483,editorVersion=483,candidateHashes=c['candidateHashes'],
    receipts={k:dict(path=str(out/(k+'-result.json')),sha256=sha(out/(k+'-result.json'))) for k in rows},
    checks=sum(len(r['checks']) for r in rows.values()),
    recipe=dict(id='jump_core_v1',trialOnly=True,inputUnits=8,feeCR=600,arrivals=2,capacityU=4,inputCost=job['input_cost'],totalCost=job['input_cost']+600),
    observed=dict(creditsBeforeStart=before['credits'],creditsAfterFit=fit['credits'],creditsAtForeignPort=end['credits'],
        beforeCycle=before['economy']['market']['cycle'],afterCycle=end['economy']['market']['cycle'],
        coreFitEntries=sum(r['kind']=='module_fit' and r['recipe']=='jump_core_v1' for r in end['economy']['ledger'])),
    reusedNavigation=dict(path=str(L/'Automation/Evidence/Interstellar487/review.json'),sha256=sha(L/'Automation/Evidence/Interstellar487/review.json'),unchangedCandidateFiles=navigation),
    coreComparison=dict(path=str(out/'core-comparison.json'),sha256=sha(out/'core-comparison.json'),results=comp['results']),
    storage=dict(path=str(out/'save-core.json'),sha256=sha(out/'save-core.json'),passed=storage['passed']),
    limits=['Trial values are not published balance','No Slate selection, world scene, foreign economics or GPU/ordinary client acceptance',
            'Ownership reader checked; a complete K01/C03 physical switch has not been tested in this candidate',
            'The historical twelve freight/transport/mine core failures remain; no new failures'],
    personalSaveAccessed=False,productionSourceUnchanged=True,hostRestored=True,newImages=[])
write(E/'review.json',review)
block=f'''## MAIN488 · 制造跃迁核心与按船准入（Codex，2026-11-12）

用户已确认制造并安装跃迁核心。Tools/Interstellar488隔离候选沿用制造工单；试算8U自营配件+600CR，两段异港航程后回启明空舱安装，占4U，与冷链相加。随本船保留、不逐次收费；数值未发布。制造、安装、航道选择/离港/入场读取真实module_fit，不增加独立重复所有权字段。

原生定向{review['checks']}项通过，跨独立进程保留工单；真实面板报价/拒写/原位重试、材料出舱归位、两段现有自动导航、安装拒写重试、重进、冷链旧配方、安装后首次跨星系入港通过。实测配件成本{job['input_cost']}，设备合计{job['input_cost']+600}，制造前余额{before['credits']}→安装后{fit['credits']}，跨星系停靠仍{end['credits']}，只记一笔核心安装。制造资产转设备投资一次，核心不误授冷链专长，按船读取不会借给另一船。完整物理换船尚未验。

schema24/envelope33只在新配方提交时升级，旧独立档加载不迁移，原字节升级归档；未知配方保护原档。航道入口保留较高schema，避免核心安装后被降回23。共享存储回归通过；共同核心没有新增失败，Cold473原有货运4/运输6/矿业2仍失败，不称全绿。MAIN487未改的导航证据复用。详见Interstellar488/review.json。

没有写入正式工程或个人档。桌面/编辑器MAIN483；Slate产品选择、第二星系场景/贸易、普通Shipping/GPU与发布继续待接。本轮无新实拍。普通令牌NullRHI、3动作低优先级，无窗口/键鼠/GPU，宿主源码和二进制已还原。只按同SHA计划清理本轮重复宿主回退，独立档/唯一证据/热缓存保留。

Claude仍做MAIN484 P15左舷作业灯，未发现新交付，不改派或重复提示词；P14只待甲板补灯实拍。阶段4继续，阶段5未开始，长期目标未完成。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(p,'## MAIN488 · 制造跃迁核心与按船准入','## MAIN487 · 跨星系实际导航适配',block+'\n\n')
p=L/'Docs/总体策划.md';raw=p.read_bytes();t=raw.decode('utf-8');a=t.index('**MAIN487当前状态');b=t.index('**MAIN484历史状态',a)
new='**MAIN488当前状态（2026-11-12）**：隔离候选完成制造/按船安装跃迁核心、两段制造航程与安装后首次跨星系入港；费用占位仅试算，事务/重进通过，生产未接。阶段4继续接产品选择、第二星系场景和贸易，再实际客户端/GPU发布；阶段5未开始。桌面/编辑器MAIN483，P14待P15补灯。见Interstellar488/review.json。\n\n'
md.atomic_write(p,md.crlf(t[:a]+new+t[b:]),expected=raw)
print('MAIN488 results and duplicate-only cleanup plan recorded')

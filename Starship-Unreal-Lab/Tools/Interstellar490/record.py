import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
E=L/'Automation/Evidence/Interstellar490';current=read(E/'native-current.json');out=Path(current['folder'])
results={k:read(out/(k+'-result.json')) for k in ('native','reopen')}
assert current['passed'] and all(v['passed'] for v in results.values())
money=read(out/'money.json');core=read(out/'core-comparison.json');storage=read(out/'save-core.json')
prior=read(L/'Automation/Evidence/Interstellar489/cleanup-provenance.json')
kept={Path(r['retained']).name:r['retained'] for r in prior['files']};cleanup=[]
for folder in sorted((E/'native').iterdir()):
    assert read(folder/'host-restored.json')['passed']
    for p in (folder/'host-rollback').iterdir():
        q=Path(kept[p.name]);assert sha(p)==sha(q)
        cleanup.append(dict(path=str(p),retained=str(q),sha256=sha(p),bytes=p.stat().st_size))
write(E/'cleanup-provenance.json',dict(host=prior['host'],files=cleanup))
s=(L/'Tools/Interstellar489/cleanup.ps1').read_text('utf-8').replace('Interstellar489','Interstellar490').replace('MAIN489','MAIN490').replace('$rows.Count -ne 4',f'$rows.Count -ne {len(cleanup)}')
(H/'cleanup.ps1').write_text(s,encoding='utf-8',newline='\n')
write(E/'review.json',dict(task='MAIN490',status='isolated-economic-roundtrip-verified',installed=False,gpuVerified=False,
    checks=sum(len(v['checks']) for v in results.values()),candidateHashes=current['candidateHashes'],money=money,
    receipts={k:dict(path=str(out/(k+'-result.json')),sha256=sha(out/(k+'-result.json'))) for k in results},
    coreComparison=dict(path=str(out/'core-comparison.json'),sha256=sha(out/'core-comparison.json'),results=core['results']),
    storage=dict(path=str(out/'save-core.json'),sha256=sha(out/'save-core.json'),passed=storage['passed']),
    initialProbeCorrection=dict(folder=str(E/'native/20261112-154002-921362'),
        reasons=['Independent legacy double/floor price calculation totals 1373, not idealized 1374',
                 'Existing TradePanel clears rejected quotes and requires explicit Preview before retry; product unchanged']),
    limits=['No physical foreign port, ordinary Shipping UI, GPU or publication yet','Trial economy values, not published balance',
            'Twelve pre-existing shared-core failures remain unchanged; no new failures'],
    desktopVersion=483,editorVersion=483,productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,newImages=[]))
block='''## MAIN490 · 工业港首条跨星系贸易往返（Codex，2026-11-12）

隔离候选用现有货物完成同档往返：麦穗购8U食品→寂静中继→工业港售食品购8U配件→中继→远望售配件。工业港仅收食品、出配件，不新建货种/订单/船厂。食品成本321、实收1373；配件成本546、实收669；余额11857→13032，已实现净收1175，货舱清空。该数值来自当前独立档的实际逐件报价，不保证未来利润。

首次停靠拒写不开放库存；C重试只开一次市场。交易拒写钱货库存账本和文件不变，按现装重新报价后确认一次。返回途中跨进程重进，明确C继续，市场只按实际到港推进；结算后重进不重复入账。23项定向检查通过；存储原子检查通过；共用核心无新增失败，Cold473历史货运4/运输6/矿业2仍失败。首轮探针两处错误已更正并保留：食品浮点逐件向下取整1373；TradePanel失败后清报价，不能假定原按钮直接确认。未改游戏旧规则来迎合探针。

工业港规则1在首次成功停靠才入schema25/envelope34；旧档加载不补开市场，未知规则保护原文件。制造/按船核心、已过导航分支和玩家入口继承MAIN488/489，不再重复其全链。回执Interstellar490/review.json。原生不是场景或GPU验收；下一步补工业港站体、星系背景归属和普通客户端。生产/个人档/Unity/冻结包未改，桌面编辑器仍MAIN483；本轮无新实拍。

普通令牌NullRHI、3编译动作低优先级、无窗口键鼠；测试结束，宿主已还原。仅按同SHA计划清理两次运行的8个重复回退文件，唯一证据/独立档/热缓存保留。Claude P15任务未变，不重复派工。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(p,'## MAIN490 · 工业港首条跨星系贸易往返','## MAIN489 · 跃迁核心制造与航道界面入口',block+'\n\n')
p=L/'Docs/总体策划.md';raw=p.read_bytes();t=raw.decode('utf-8');a=t.index('**MAIN489当前状态');b=t.index('**MAIN484历史状态',a)
new='**MAIN490当前状态（2026-11-12）**：制造/安装跃迁核心与航道准入已在隔离候选验证；首趟跨星系食品/配件往返原生通过，同档净收1175CR。继续补工业港真实场景、星系背景归属及普通Shipping/GPU，不宣称阶段4已完成；阶段5未开始。桌面/编辑器MAIN483；P14待P15补灯。见Interstellar490/review.json。\n\n'
md.atomic_write(p,md.crlf(t[:a]+new+t[b:]),expected=raw)
print('MAIN490 recorded; eight duplicate rollback files planned for cleanup')

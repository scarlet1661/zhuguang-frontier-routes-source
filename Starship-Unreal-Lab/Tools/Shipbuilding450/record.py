"""Write only verified results, preserving parallel author log additions."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Shipbuilding450';ROOT=LAB.parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before,atomic_write,crlf
n=read(E/'native-current.json');folder=Path(n['folder'])
assert n['passed'] and n['hostRestored'] and sources()==n['productionSourceHashes']
journey=read(folder/'journey.json');reopen=read(folder/'reopen.json');comparison=read(folder/'core-comparison.json')
assert journey['passed'] and reopen['passed'] and all(r['passed'] or r['failures']==r['baselineFailures'] for r in comparison.values())
assert read(folder/'baseline/save-core.json')['passed'] and read(folder/'candidate-core/save-core.json')['passed']
clean=read(E/'cleanup.json');figs=read(E/'figures.json')
assert all(sha(Path(r['path']))==r['sha256'] for r in figs['images'])
for r in n['candidate']['changes']:assert sha(LAB/'Tools/Shipbuilding450/candidate'/r['path'])==r['sha256']
cost=read(folder/'accounting.json');owned=read(folder/'owned.json');ship=owned['economy']['shipbuilding']['ships'][0]
def ref(p):return dict(path=str(p),sha256=sha(p))
review=dict(task='MAIN450',status='Isolated shipbuilding transaction and ownership verified; no playable C03 yet',nativeVerified=True,
 gpuVerified=False,installed=False,personalSaveAccessed=False,productionUnchanged=True,desktop=448,editor=448,
 journeyChecks=len(journey['checks']),reopenChecks=len(reopen['checks']),journey=ref(folder/'journey.json'),reopen=ref(folder/'reopen.json'),
 coreComparison=ref(folder/'core-comparison.json'),coreAllGreen=False,baselineKnownFailures=sum(len(r['baselineFailures']) for r in comparison.values()),
 saveCore=ref(folder/'candidate-core/save-core.json'),recipe=dict(parts=40,fee=4000,arrivals=4,balancingApproved=False,prototypeOnly=True),
 accounting=dict(materialCost=ship['construction_cost']-4000,buildFee=4000,newShipCost=ship['construction_cost'],finalCredits=owned['credits'],duplicateCashCharge=False),
 candidate=ref(E/'candidate.json'),figures=ref(E/'figures.json'),figuresInspected=True,figuresAreGameScreenshots=False,
 implemented=['Batch supply with proportional cost, reversible withdrawal before construction','Exactly once fee and durable work order; actual different-port arrivals advance work',
 'Ready handover creates one parked C03 identity, retains active K01','Canonical ledger replay, new-save archive and future-version guard','Cross-process load and ordinary buy/sell remain usable'],
 limitations=['40U / 4000CR / four arrivals are test calibration, not approved balancing','C03 body/interior/boarding/physical loading/switching unavailable',
 'No player-facing shipyard menu or ordinary-client/GPU verification; no release','Twelve existing baseline freight/transport/mining audit failures unchanged; not represented as full green'],
 next=['Inspect delivered C03 engineering greybox and fit actual doors, lift, cargo and robot','Integrate safe own-ship switching and confirm cold-service tradeoffs','Set build recipe using operating evidence, add shipyard UI, ordinary-client verify then publish'],
 authorTask='MAIN449 unchanged; no new UI or repeated package requested',cleanup=ref(E/'cleanup.json'),bytesFreed=clean['bytes'],noBackgroundTests=True)
write(E/'review.json',review);write(LAB/'Docs/ArtContracts/SHIP-CONSTRUCTION-main450-review.json',review)
old='给Claude：MAIN449雪鸮灰模主任务和同包冷却检修空间备用不变；已落盘契约e1635f00…继续，直接复用测量。无需为本轮造船事务出新UI、模型或包；40U/4000CR/四次到站不是作者制作参数。个人档完全不读写，Unity/冻结包保持，后台普通令牌NullRHI，测试后恢复宿主并按白名单清理重复临时物。结果后补本段。'
new=f'''隔离原生专项{len(journey['checks'])}项、二进程{len(reopen['checks'])}项已通过，真实装卸与四次异港导航到站完成。第一批4U，可取回1U再交回，后续20U+16U分批入库；材料成本{ship['construction_cost']-4000}CR，开工费4000，领船成本{ship['construction_cost']}、余额{owned['credits']}CR，归属一艘commissioned-1雪鸮，当前仍红隼。交件/取回/开工/领船拒写、旧字节备份、并发写入冲突、篡改与未来版本保护通过；跨进程恢复后真实买卖与装卸仍可用。证据Shipbuilding450/native-current.json、review.json。基线和候选完整原生对比：农业/维修/船员通过，货运4/运输6/矿业2条既有失败一致，无新增失败；两次存档核心通过，不能称所有旧核心绿色。

正式源码/桌面/编辑器仍448，新工单与归属仅隔离候选；原生不是新船几何、实际换船或Shipping通过。两张图为本轮原生数据示意，不是玩家实拍。宿主源与二进制已恢复，测试结束；按同SHA保留回退后清理{int(clean['bytes'])}字节重复备份，唯一源/日志/合成档和热缓存保留。首次沙箱预检拒绝构建缓存后，通过受审调用以普通令牌运行，零GPU/OS键鼠/窗口。个人档完全未访问，Unity与作者冻结包保持。

给Claude：MAIN449灰模与同包检修空间备用继续，复用已做测量；无需为本轮另做造船UI或重复出包，测试配方不作为美术契约或正式数值。后续以灰模装配、真实货梯/通行和安全换船为下一实质关口。'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
 raw=p.read_bytes();assert raw.count(crlf(old))==1
 update=raw.replace(crlf(old),crlf(new)).replace(crlf('## MAIN450 · 委托造船材料、工单与归属（Codex，2026-11-11，进行中）'),crlf('## MAIN450 · 委托造船材料、工单与归属（Codex，2026-11-11，隔离原生已验）'))
 atomic_write(p,update,expected=raw)
insert_before(LAB/'Docs/总体策划.md','**MAIN449当前状态',f'''**MAIN450当前状态（2026-11-11）**：固定船型委托造船已在隔离引擎接通分批交件、开工前取回、付款、四次异港航程和领船唯一归属；探针40U/4000CR非正式定价。已记录的C03仍停放，未提供第二艘可登船/驾驶/安全切换的实体船。正式仍448。雪鸮灰模、港内适配与真实换船随后推进；阶段3尚未完成，第二星系与公司经营没有提前标成已做。回执SHIP-CONSTRUCTION-main450-review.json；旧核心12条已知基线失败与候选一致，后续发布不可混称全绿。

''',identity='**MAIN450当前状态')
prompt='继续按 MAIN449 已落盘契约完成雪鸮 C-03 工程灰模，复用已有测量；主要任务和同包冷却检修空间备用不变。MAIN450 的造船事务已在隔离测试通过，不需要你另做造船界面，也不要把40U/4000CR/四次到站当作正式参数。优先交能验证登船、转运、货梯和检修通路的分件、挂点与扫掠证据；保持原轮廓，最多四张低成本CPU检视图。发生净空冲突按契约停止受影响部分并列出尺寸。保留源与冻结包，清理可再生临时文件，不动Unreal、Unity或存档。'
(E/'claude-prompt.txt').write_bytes(prompt.encode())
print(dict(checks=len(journey['checks'])+len(reopen['checks']),baselineKnownFailures=review['baselineKnownFailures'],cost=review['accounting'],freed=clean['bytes']))

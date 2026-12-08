"""Record completed CPU milestone; captain-career goal remains active."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel449';ROOT=LAB.parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before,atomic_write,crlf
native=read(E/'native-current.json');folder=Path(native['folder']);result=read(folder/'native.json');clean=read(E/'cleanup.json');figures=read(E/'figures.json')
assert native['passed'] and native['hostRestored'] and native['productionSourceHashes']==sources()
assert result['passed'] and len(result['checks'])==12 and all(x['passed'] for x in result['checks'])
assert read(folder/'compile-safety.json')['exitCode']==0 and read(folder/'layout-safety.json')['exitCode']==0
for row in native['candidate']['changes']:assert sha(LAB/'Tools/Vessel449/candidate'/row['path'])==row['sha256']
contract=LAB/'Docs/ArtContracts/ART-SHIP-C03-greybox-main449.json';c=read(contract)
assert all(sha(ROOT/r['path'])==r['sha256'] for r in c['references'])
assert all(sha(Path(r['path']))==r['sha256'] for r in figures['images'])
def ref(p):return dict(path=str(p),sha256=sha(p))
receipt=dict(task='MAIN449',status='Isolated engineering candidate passed; C03 physical art not delivered or installed',
    nativeVerified=True,gpuVerified=False,installed=False,productionUnchanged=True,personalSaveAccessed=False,
    checks=12,native=ref(folder/'native.json'),candidate=ref(E/'candidate.json'),contract=ref(contract),
    figures=ref(E/'figures.json'),figuresInspected=True,figuresAreGameScreenshots=False,
    reuse=dict(baseline='MAIN448 ordinary production sources',oldPlanner='Exact prior WayfarerCargo::Plan compiled alongside candidate only in test host',scope='No repeated manufacturing UI, ship movement, cold-chain balancing or GPU checks'),
    completed=['Stable versioned K01/C03 definition candidates, unknown versions and unready ship rejected','Read-only deterministic legacy identity, no new persistent fields or invented purchase','24 K01 capacity/packing comparisons and three mixed-contract loading comparisons agree with old planner','Four complete8U C03 bays including index2; no lost or mixed ownership at boundaries','20U contract plus12U own cargo packs into four bays','Invalid layout/overflow rejects without partial planning output','Real K01 buy, cargo queue, two independent-store reopens and sale/unload use candidate planner'],
    limits=['C03 32U is prototype capacity only','No ship-build fee/material order or multi-ship save migration implemented','Real C03 hull/interior/collision/rover binding/boarding and safe switching remain unimplemented','No GPU or player screenshot this round; figures are native-data diagrams'],
    next=['Receive Claude C03 greybox and inspect new geometry/interfaces only','Generalize actual cargo/door/rover and character bindings using declared ship markers, verify safe port fit','Set C03 cold-service tradeoffs and construction recipe from actual operating evidence','Implement atomic construction order, unique ship ownership and safe dock switching; verify/release as ordinary client'],
    desktopVersion=448,editorVersion=448,cleanup=ref(E/'cleanup.json'),bytesFreed=clean['bytes'],
    noBackgroundTests=True,authorWork='MAIN449 greybox primary and cooling-service-space backup; author read-only v2.1 measurements reused')
write(E/'review.json',receipt);write(LAB/'Docs/ArtContracts/ART-SHIP-C03-engineering-main449-review.json',receipt)
old='工程在Tools/Vessel449隔离候选建立稳定船型定义与按船型规划货位；先对照已发布红隼五货位结果，解除新船必须复用五个位置/上层索引的限制。未开启购船、换船或写新存档；价格、建造工期、泊位/实际扫掠、第二船模型接入尚待后续。验证结果后补本段；个人档不读取，已发布448保持。'
new=f'''工程验收完成：Tools/Vessel449四文件隔离候选建立版本化船型定义、只读旧船身份与按船型的货位规划。原生12项通过：红隼六种容量/24组与旧实现逐格/逐箱一致，另核三组委托装载；雪鸮四个完整8U含第3位，20U委托+12U自营混装不丢货；非法布局/溢出拒绝。现有K01实际买入→装卸→重进→卖出→归位→重进通过，源宿主已恢复。证据Vessel449/native-current.json、review.json；不是新船实际通行/装卸或GPU通过。

本轮未开启购船/换船、未写新存档字段，正式源码/资产和桌面编辑器448保持；候选源等待灰模接入阶段，不把仅参数或旧K01模型冒称第二艘船。后续继续船体/货梯/机器人绑定与泊位扫掠，再落实建造工单和安全换船事务。两张native数据图见Vessel449/figures，明确CPU示意而非游戏实拍；没有为此重跑旧界面或封包。

已核对保留MAIN446同SHA回退后清理4个重复构建备份，{int(clean['bytes'])}字节（约125MiB）；唯一原生证据、源恢复清单、合成档和热缓存保留。首次沙箱预检访问UBT缓存被拒，在启动dotnet前停止；按受审权限使用普通令牌固定宿主完成。所有测试退出，无GPU/OS键鼠/窗口，个人档完全未访问；Unity、冻结包和作者源未改。'''
for path in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
 raw=path.read_bytes();needle=crlf(old);assert raw.count(needle)==1
 updated=raw.replace(needle,crlf(new)).replace(crlf('## MAIN449 · 固定船型建造前置：雪鸮工程灰模与船型货位接口（Codex，2026-11-11，进行中）'),crlf('## MAIN449 · 固定船型建造前置：雪鸮工程灰模与船型货位接口（Codex，2026-11-11，CPU已验）'))
 atomic_write(path,updated,expected=raw)
planning='''**MAIN449当前状态（2026-11-11）**：MAIN448已将首个实用模块制造与真实预览发布到桌面、编辑器；445/444等以下状态是当时快照。沿用户长期目标开始固定船型建造前置，按6.5的雪鸮优先顺序：作者制作已确认C03 v2.1可操作工程灰模，工程四货位规划候选通过NullRHI，仍未提供第二艘可购买/可驾驶的船。C03试件4×8U、双检修设备空间是小样参数；冷链优势、最终货量、质量、船速、船价和建造材料/工期要通过经营及实际船体适配再冻结。新船不直接套K01模型，也不因船型定义存在就开启换船。下一实质关口为分件装配、地表和机库净空、实际装卸/登船，以及唯一归属和原子建造/换船。未启动NPC代运或第二星系制作；完整船长生涯目标保持。

'''
insert_before(LAB/'Docs/总体策划.md','**MAIN445模块制造候选',planning,identity='**MAIN449当前状态')
print(dict(nativeChecks=12,productionUnchanged=True,desktop=448,freedBytes=clean['bytes'],pictures=2,contractSHA=sha(contract)))

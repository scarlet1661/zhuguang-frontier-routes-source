"""One result entry in each existing log; preserve parallel author edits."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Cargo451';ROOT=LAB.parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import atomic_write,crlf,insert_before
n=read(E/'native-current.json');run=Path(n['folder']);journey=Path(n['journeyFolder'])
assert n['passed'] and n['hostRestored'] and sources()==n['productionSourceHashes']
main=read(journey/'journey.json');reopen=read(journey/'reopen.json');clean=read(E/'cleanup.json');figs=read(E/'figures.json');cargo=read(E/'cargo-comparison.json')
assert main['passed'] and reopen['passed'] and cargo['scopePassed']
assert all(sha(Path(p['path']))==p['sha256'] for p in figs['images'])
assert all(sha(LAB/'Tools/Cargo451/candidate'/p['path'])==p['sha256'] for p in n['candidate']['changes'])
def ref(p):return dict(path=str(p),sha256=sha(p))
r=dict(task='MAIN451',status='Isolated cargo runtime and native components verified; actual C03 integration pending',nativeVerified=True,gpuVerified=False,installed=False,desktop=448,editor=448,
 personalSaveAccessed=False,productionUnchanged=True,journey=ref(journey/'journey.json'),journeyChecks=len(main['checks']),reopen=ref(journey/'reopen.json'),reopenChecks=len(reopen['checks']),
 candidate=ref(E/'candidate.json'),cargoComparison=ref(E/'cargo-comparison.json'),coreComparison=ref(run/'core-comparison.json'),allLegacyAuditsGreen=False,
 implementation=['Dynamic per-vessel bay count, capacity and upper/lower packing','Explicit UE-centimetre cargo/rover/mechanism tracks; K01 original branch retained',
 'Continuous loading/unloading, crew occupancy, boarding pause and final return','Reuse actual cargo assets, capacity labels and Pawn contacts','Atomic reject of invalid rebind/state; schema19 supply/withdraw durable cross-process'],
 remaining=['C03 author greybox not delivered at initial inspection','Synthetic track is not approved actual door/lift clearance or ship sweep','New ship mechanisms, cabin/robot paths, UI capacity and safe switching remain to integrate','No Shipping or visual release; ordinary desktop/editor448 retained'],
 regression='12 full-core baseline failures unchanged; two legacy cargo-label delivery failures and absent legacy label-face fixture also reproduced with current production source. Movement/packing/contact assertions pass separately.',
 attempts=['First map load took UE non-client default Listen path; endpoint guard killed test and restored host. Fixed test-only GIsClient scope.',
 'One runner filename collision overwrote core detail with wrapper report; fixed to core-run.json. Completed journey/reopen reused unchanged.',
 'Legacy cargo aggregate false investigated against fresh unmodified production baseline; not disguised as all-green.'],
 cleanup=ref(E/'cleanup.json'),bytesFreed=clean['bytes'],figures=ref(E/'figures.json'),figuresInspected=True,figuresAreGameScreenshots=False,noBackgroundTests=True,authorTask='MAIN449 unchanged; do not use synthetic test paths as artistic layout')
write(E/'review.json',r);write(LAB/'Docs/ArtContracts/SHIP-CARGO-main451-review.json',r)
old='Claude仍按MAIN449做灰模与同包检修空间，不另派任务、不要求为工程合成路径重出包。个人档完全不访问，Unity与作者冻结包保持；普通令牌无窗口NullRHI、无GPU/OS输入，结束恢复宿主并清重复临时物。'
new=f'''本轮原生主链{len(main['checks'])}项、二进程{len(reopen['checks'])}项通过：四个8U货位连续装卸，人员阻挡/移开、最后归位、非法路径不变、实际货箱标签与Pawn碰撞；造船交4取1的拒写/重试和跨进程再交1通过。角色/船体净空仍未验，合成路径不是作者批准尺寸。红隼{cargo['packingStates']}种装箱、{cargo['transferFrames']}帧原路径对照、{cargo['caseFrameCount']}货箱组件位置检查通过；原生货签旧综合检查本身未全绿：缺旧面片夹具、医疗/矿业交付旧夹具两失败均用当前448未改源码复现。完整核心12条旧失败亦与450基线一致，不以通过数掩盖。

第一次地图加载因命令行GIsClient=false触发UE默认Listen，端口监测停止自有进程并恢复宿主；测试入口明确单机后零窗口/端点通过。一次报告同名覆盖修为core-run.json，只重收核心，已过主链/重进按相同源码复用。证据Cargo451/review.json、native-current.json、cargo-comparison.json；宿主均已恢复、测试均退出。保留同SHA回退后清理{int(clean['bytes'])}字节重复备份，唯一日志/合成档/源恢复清单与热缓存保留。

正式源码、桌面与编辑器仍448；本轮没有可玩的雪鸮或新实拍，两张图为原生测试数据CPU示意。个人档完全未访问，Unity与作者冻结包不动。Claude继续MAIN449灰模与同包检修空间，工程合成路线不能作为作者尺寸要求，不新增返修或出包。下一实质关口仍为灰模实际装配/门梯/登船/机器人通路与安全换船。'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    raw=p.read_bytes();assert raw.count(crlf(old))==1
    update=raw.replace(crlf(old),crlf(new)).replace(crlf('## MAIN451 · 按船型装卸与搬运路径（Codex，2026-11-11，进行中）'),crlf('## MAIN451 · 按船型装卸与搬运路径（Codex，2026-11-11，隔离原生已验）'))
    atomic_write(p,update,expected=raw)
insert_before(LAB/'Docs/总体策划.md','**MAIN450当前状态','''**MAIN451当前状态（2026-11-11）**：新船货位、搬运轨迹与货箱表现已在隔离引擎改为按船型绑定，四个完整8U货位连续装卸和交件事务重进已验；默认红隼逐帧运动不变。合成路径不能替代雪鸮门梯/净空/扫掠，尚未实现可登船驾驶的新船与安全换船。正式桌面/编辑器仍448，下一按作者灰模接实物。回执SHIP-CARGO-main451-review.json；旧综合检查的基线失败单独保留。

''',identity='**MAIN451当前状态')
prompt='继续MAIN449雪鸮工程灰模及同包冷却设备检修空间。工程已接好按船型配置的装卸与货箱表现，仍等你的实际装配、货位、门梯端点和通路证据；不要依据Cargo451的合成测试路线改模型，也不用另出造船UI或重复测量。保持已确认轮廓，按既有契约交一套完整灰模；明确净空冲突才另列问题。保留冻结包、可编辑源和唯一证据，清理可再生临时产物。'
(E/'claude-prompt.txt').write_bytes(prompt.encode())
print(dict(task='MAIN451',journeyChecks=len(main['checks']),reopenChecks=len(reopen['checks']),freedBytes=clean['bytes']))

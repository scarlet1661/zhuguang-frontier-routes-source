"""Record the isolated fix and retained failures without declaring release readiness."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold469'
sys.path[:0]=[str(L/'Tools'),str(Path(__file__).parent)]
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import atomic_write,crlf
from record import entry

primary=E/'native/20261111-205339-921089'
follow=E/'native/20261111-205707-296104'
storage=Path(read(E/'native-current.json')['folder'])
p=read(primary/'native.json');f=read(follow/'native.json');r=read(follow/'reopen.json')
assert all(x['passed'] for x in p['checks'][:14]) and not p['passed']
assert f['passed'] and r['passed'] and read(storage/'save-core.json')['passed']
for folder in (primary,follow,storage):
    assert read(folder/'overlay.json')==read(L/'Tools/Cold469/overlay.json')
    assert read(folder/'host-restored.json')['passed'] and sources()==read(folder/'source-hashes.json')
comparison=read(follow/'core-comparison.json')['results']
assert all(x['passed'] or x['failures']==x['baselineFailures'] for x in comparison.values())
prior_failures=sum(len(x['failures']) for x in comparison.values())
cleanup=read(E/'cleanup.json');assert cleanup['completed']
repaired=read(primary/'repaired.json');carried=read(primary/'carried-available.json')
old=read(Path(read(L/'Automation/Evidence/Cold468/native-current.json')['folder'])/'C03-standby-settled.json')
for folder,label in ((primary,'thermal'),(follow,'thermal'),(follow,'reopen'),(storage,'save-core')):
    guard=read(folder/(label+'-safety.json'))
    assert guard['windows']==0 and guard['endpoints']==0
    assert guard['exitCode']==(7 if folder==primary else 0)
review=dict(task='MAIN469',focusedLifecyclePassed=True,saveCorePassed=True,fullNativePassed=prior_failures==0,
    noNewCoreFailures=True,retainedBaselineFailures=prior_failures,
    scope='Isolated source overlay; changed repair/order lifecycle, save migration, native core and second-process recovery. Not ordinary-client or release acceptance.',
    evidence={str(q):sha(q) for q in (primary/'native.json',follow/'native.json',follow/'reopen.json',follow/'core-comparison.json',storage/'save-core.json')},
    reusedPrimaryChecks=[x['name'] for x in p['checks'][:14]],originalPartialRunPassed=False,
    overlay=read(L/'Tools/Cold469/overlay.json'),testPlan=str(E/'test-plan.json'),
    actual=dict(originalCredits=old['credits'],afterRepairCredits=repaired['credits'],corePurchaseCR=old['credits']-repaired['credits'],
        coreInstalls=sum(x['kind']=='pump_install' for x in repaired['economy']['ledger']),faultRetained=not carried['voyage']['resolved'],
        newOrderSerial=carried['serial'],faultSerial=carried['voyage']['cooling_serial'],repairComplete=repaired['voyage']['resolved'],
        paidReceiptUnchanged=old['receipt']==repaired['receipt']),
    userDecision='Backup cooling preserves freight; unresolved fault limits speed. Accepted this turn; speed adapter not yet implemented.',
    open=['Native core retains 12 pre-existing failures; not a fully green regression','Ordinary-client rendering and input remain pending','Speed penalty and production integration remain to implement'],
    productionSourceUnchanged=True,hostRestored=True,gpuVerified=False,installed=False,personalSaveAccessed=False,
    cleanupBytes=int(cleanup['bytes']),gate=read(E/'gpu-gate.json'))
write(E/'review.json',review);write(L/'Docs/ArtContracts/C03-cold-lifecycle-main469-review.json',review)
entry(f'''C468-01已在隔离候选修复：新订单/新合同/自由启航保留未修冷却故障与维修步骤；结算后可使用原有泵芯购买、领取、更换、复测。实际独立档2857→2737CR仅购买一枚泵芯120CR，更换无二次扣款，旧BR-007结算单1830CR逐字段不变。更换后未复测时换订单保留原安装流水；复测成功才恢复，未修仍被现有换船守卫拒绝，修后换红隼与第二进程重进通过。

跨序号仅新增可选voyage.cooling_serial，首次携带为schema21/envelope30，精确保留旧v29字节归档；拒写不迁移、不丢故障或备件。原生存储185份历史状态往返和现有保护/恢复检查通过。六组核心重跑没有新增失败，原有{prior_failures}项失败完整保留，不能称完整回归全绿。

失败分开留证：首轮验收标签const TCHAR*误转bool造成编译失败；第二轮14项核心路径已过，换船合成泊位缺scene_context，修夹具后仅续测剩余项；保存检查缺宿主只读历史夹具退出4，补现有夹具后仅续测存储。没有放宽断言、改原始失败报告或重复已验长航线。回执Cold469/review.json按SHA合并独立证据。

用户已明确选择“备用冷却保货，故障时限速”，替代此前造价/限速待选；下一工程接实际速度上限与修后恢复，不拉长量子时长。当前13文件仍在Tools/Cold469/candidate，正式源码与普通MAIN464 r2未改。宿主已恢复，清理16个同SHA重复备份释放{int(cleanup['bytes'])}字节；唯一回退、独立档、失败证据与作者源保留。图形门禁末次无用户游戏、GPU约8%，MAIN464普通客户端正在另行验收，不能提前写发布通过。Claude继续MAIN465外观材质，无新增返修或重包。''')
p=L/'Docs/总体策划.md';raw=p.read_bytes();assert raw==crlf(raw)
marker='**MAIN468实际航次补充**：'.encode()
note='**MAIN469后续决定**：用户确认雪鸮备用冷却保货、故障时限速，修复后恢复。跨订单故障保留与结算后维修已在隔离候选通过定向原生/存储及跨进程检查；未安装，限速适配待接，量子时长不以此拉长。旧核心12项失败仍保留。\n\n'
assert raw.count(marker)==1 and b'MAIN469' not in raw
atomic_write(p,raw.replace(marker,crlf(note)+marker,1),expected=raw)
print('MAIN469 isolated fix recorded; speed decision accepted; ordinary-client release still separate.')

"""Record only the new native business evidence; author packages remain read-only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Specialization444'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,atomic_write,crlf
from Workflow import acceptance

current=read(E/'native-current.json');folder=Path(current['folder'])
native=read(folder/'business-native.json');comparison=read(folder/'business-comparison.json')
assert current['passed'] and current['hostRestored'] and native['passed'] and comparison['passed']
assert current['sourceHashes']==sources()
assert all(x['passed'] for x in native['checks'])
acceptance.validate_plan(LAB/'Automation/Evidence/Quantum441/normal-r4',441)
rows=comparison['outcomes'];assert [x['net'] for x in rows]==[2667,1674,1816]
gate=read(LAB/'Automation/Evidence/Quantum441/terminal-r4/gpu-gate.json')
pending=LAB/'Automation/Evidence/Quantum441/pending-release.json';state=read(pending)
state.update(latestGate=gate,lastReview='MAIN444',backgroundWorkerRunning=False);write(pending,state)
cleanup=read(E/'cleanup.json')
receipt=E/'review.json'
write(receipt,dict(task='MAIN444',passed=True,scope='Native business-path outcomes, not a new game build or visual acceptance',
    sourceHashes=current['sourceHashes'],native=dict(path=str(folder/'business-native.json'),sha256=sha(folder/'business-native.json')),
    comparison=dict(path=str(folder/'business-comparison.json'),sha256=sha(folder/'business-comparison.json')),
    seed=read(folder/'seed-provenance.json'),routes=rows,
    conclusions=['General cargo Mk1 fits 28U industrial order; cold Mk1 is rejected with 4U shortage.',
                 'Same deterministic pump event and 78.12 simulated voyage seconds: quality89 vs99, loss156 vs14, net1674 vs1816.',
                 'Manufactured module inputs cost322 plus assembly300 remain a single622 investment; holdMk1 is a separate900 purchase.',
                 'Industrial sample net2667 includes357 tierII premium; sample draw99 avoids interception, not an expected-risk-adjusted return.'],
    limits=['NullRHI candidate gameplay, no GPU/Slate/manual experience.',
            'Finite-position callback does not prove physical hull clearance.',
            'No average profit/per-minute balance, no spare-cargo trading estimate, no new ship or manufacturing job.'],
    gpuGate=gate,gpuVerified=False,desktopUpdated=False,desktopVersion=437,sourceModified=False,
    candidate441InputsUnchanged=True,personalSaveAccessed=False,hostRestored=True,
    cleanup=dict(path=str(E/'cleanup.json'),files=len(cleanup['files']),logicalBytes=cleanup['bytes']),
    authorTask='MAIN443 UI15 P1 remains unchanged; no extra author package, picture or check required.'))

block='''## MAIN444 · 两条船舶专长经营路线补证（Codex，2026-11-10，CPU完成）

上轮MAIN443已关闭UI14三个小返修并给出UI15可读版契约，本轮不重验作者包、不重派任务。首查无用户游戏、GPU31.24%；收口31.484%，未启动客户端实拍。桌面/编辑器437，MAIN441 r4输入哈希复核未变，原候选继续等待持续空闲。

已补work-business-p2三项经营留白：同一MAIN437独立档，已有冷链模块、真实购买货舱Mk1、隔热0；通用28U大宗工程物资装满并结算2667CR（含二级风险溢价357），冷链24U拒接同单、缺4U。两种配置同一泵故障与78.12秒模拟航程，通用整批冷链品质89/货损156/净收1674，冷链配置品质99/货损14/净收1816，少损142。出发余额统一8000，终值10667/9674/9816。实际装货、候选导航、交付、归位与存档读回已完成，原制造配件成本322+装配300只记一次622；扩容900单列，总改装投入1522。

26条定向原生检查通过，证据Specialization444/review.json与native-current.json。未重复MAIN437事务/迁移、MAIN439核心/56航线或界面；测试保持完整函数链，但有限位置碰撞回调、合成故障、模拟时间不能当物理/GPU/人工体验。此为无人修理的单次对照，大宗本次随机未截击；不把2667当平均收益，不外推时薪或回本趟数，剩余舱位混装盈利仍未测。

本轮没有改主工程游戏源码/配置/资产或作者包。两处自有夹具问题（JSON字符串类型、save_目录前缀）已定位修正，失败日志保留，最终宿主源码/模块/Makefile已恢复。按正向清单清理8个重复模块备份、逻辑262346442字节（约250MiB），保留一份有效回退与全部独立证据/合成档/热缓存。个人档完全未访问，Unity/冻结包保持，无常驻测试。

Claude继续MAIN443完整UI15可读版；本轮不要求重做work-business-p2、截图或资金表，也不追加零碎回填。工程下一恢复入口仍是MAIN441 r4四视图×两档，确实通过才更新桌面与编辑器。两条专长的实际取舍已有CPU依据；独立模块生产工单、委托造船与第二星系尚未实现，长期目标不收缩也不宣布完成。
'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN444 ·','## MAIN443 ·',block+'\n')

# Preserve all earlier entries and the original byte encoding.
plan=LAB/'Docs/总体策划.md';raw=plan.read_bytes();marker='**MAIN434执行补充（2026-11-10）**'.encode('utf8')
line='**MAIN444经营验证补充（2026-11-10）**：地区恢复已随MAIN435发布；K-01通用/冷链专长随MAIN437发布。新增同档CPU经营对照证明：货舱Mk1通用28U能接大宗、冷链24U缺4U；同一泵故障整批冷链通用净收1674CR、冷链1816CR，货损少142。大宗样本2667CR含357风险溢价，非平均收益。材料322+装配300构成一次622CR专长投入，扩容900单列。详见[MAIN444经营回执](../Automation/Evidence/Specialization444/review.json)。这补齐两条路线的实际结算依据，不代表新船、独立模块生产工单、委托造船或第二星系完成。当前MAIN441快速量子候选仍待实拍发布，桌面/编辑器保持437。\n\n'
if '**MAIN444经营验证补充'.encode('utf8') not in raw:
    assert raw.count(marker)==1
    at=raw.index(marker);atomic_write(plan,raw[:at]+crlf(line)+raw[at:],expected=raw)
print('MAIN444 native findings, cleanup, unchanged release identity and next task recorded.')

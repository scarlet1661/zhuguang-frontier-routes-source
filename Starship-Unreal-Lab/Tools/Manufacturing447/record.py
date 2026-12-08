"""Close the P2 review with actual native data and explicit pending client scope."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Manufacturing447'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/Workflow')]
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before
import handoff
def ref(p):return dict(path=str(p),sha256=sha(p))
a=read(E/'author-p2.json');n=read(E/'native-current.json');run=Path(n['folder']);native=read(run/'panel.json')
assert a['passed'] and n['passed'] and n['hostRestored'] and native['passed']
assert n['productionSourceHashes']==sources()
assert all(row['passed'] for row in native['checks'])
assert n['overlay']==read(LAB/'Tools/Manufacturing446/candidate/manifest.json')
old=read(LAB/'Automation/Evidence/Manufacturing446/native-current.json')
prior=Path(old['panelFolder'])/'panel.json';assert read(prior)['passed']
working=read(run/'summary-working.json');installed=read(run/'summary-installed.json')
assert working['manufacturingCost']==472 and working['ongoing']['investment']==0
assert installed['manufacturingCost']==0 and installed['ongoing']['investment']==472 and installed['credits']==9050
samples={name:ref(run/(name+'.json')) for name in ('working-haven','readonly','missing-parts','ready-with-cargo','active-contract','summary-working','summary-installed')}
write(E/'snapshots-for-claude.json',dict(task='MAIN447',nativeReceipt=ref(run/'panel.json'),snapshots=samples,
    ordinaryClient=False,gpuVerified=False,personalSaveAccessed=False,note='Actual engine outputs from independent synthetic saves; not Shipping screenshots. No author repack requested.'))
decisions={
 'M1':'不新增当前余额行。制造页保留制造费、报价后的余额；当前余额仍在现有交易/账本页读取，不由适配器计算。',
 'M2':'停靠港名由工作台外层 WFEconomy::PortName(G.Flight.State.Dock) 提供；制造面板不复制港口数据，不使用固定启明港覆盖真实外港。',
 'M3':'采纳已拥有后的 module:profile/查看船舶专长，属只读导航出口，可以保留为页面映射，无新存档字段。',
 'M4':'采纳 quoted 时显示 module:cancel/取消报价，清除临时报价；不提交事务。',
 'M5':'目前只有冷链组件一条制造配方，物品名保留本地化页面常量；未来多配方再扩显示目录。',
 'M6':'已修工程候选：工期句读取 Read.arrivals；字段缺失不画该句。原生规则仍两次异港到站，不按量子跳数或作者时钟计算。冻结 P2 保持构建时原貌。',
 'M7':'factoryCost 留在账本的厂内组件成本，不在制造页重复解释投入。',
 'M8':'已补五份真实原生面板输出：启明制造中且归位、只读、缺件、完工时有货、完工时有进行中委托；路径与 SHA 见 snapshots-for-claude.json。不要求补画五张图。',
 'M9':'采纳成功不弹重复通知；更新工单/已拥有状态。',
 'M10':'采用详情区名义 512×384、4:3 预览，已修工程候选并编译。空间不足等比适配；操作按钮独立置底。实际 Slate 栏宽、滚动与可见性待同版客户端验证，不保证作者并排排版原样照搬。',
 'M11':'采纳控制器守卫原文。feedback 优先，其次 reason；只在动作上方显示一个当前原因。',
 'M12':'已取实际 Summary：制造中 manufacturingCost=472、ongoing.investment=0；安装后前者0、后者472，余额9050。该独立档此前无其它区间改装投入，不能将472误作所有档的汇总固定值。',
 'M13':'采纳现装 CR298 无千位分隔；不为本页单独改变金额格式或重出旧图。'
}
prompt='''先读 ArtRequests MAIN447 与 ART-UI-16-manufacturing-main447-review.json。UI-16 staging-p2（9f90e8e2…）CPU 审阅通过，无作者阻断返修；staging-p0/p1/p2 和 candidate-preview-p0 保持冻结，不重做页面、模型、纹理、旧图或原检查。
M1–M13 以本轮回执为准。工程已改 arrivals 动态工期及详情区 512×384 预览；五种缺失状态与两份实际账本汇总见 Automation/Evidence/Manufacturing447/snapshots-for-claude.json（原文路径和 SHA）。制造期间成本472，安装后改装投入472、余额9050；这是同一独立档实测，不是通用固定值。无需为这些补数据单独出包。
当前制造阶段资源已齐，主要工程是合并到普通客户端并验证真实预览、输入和发布，由 Codex 完成。作者本阶段收口；现有成本映射备用项也已完成，不再为保持忙碌制作重复样板。后续若同版实拍证实具体视觉缺陷，再另目录最小修复并合并下一项有实际需求的主要交付。N374-01 仍留下一次实际 UI-11 交付，不混入本轮。保留存档、Unity、所有冻结包；不启动长渲染。'''
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
receipt=LAB/'Docs/ArtContracts/ART-UI-16-manufacturing-main447-review.json'
r=dict(task='MAIN447',package=a['package'],packageSha256sums=a['packageSha256sums'],files=19,
 status='P2 CPU presentation accepted; engine layout correction compiled and missing native evidence supplied; complete-client preview pending',
 blockingAuthorRepairs=[],allowedNext='UI16 resource stage complete. No author repack or extra renders; Codex merges ordinary client and verifies preview/input before desktop release.',
 decisions=decisions,art=ref(E/'author-p2.json'),imagesDirectlyInspected=a['images'],
 native=ref(run/'panel.json'),nativeChecks=len(native['checks']),hostRestored=ref(run/'host-restored.json'),
 reusedController=ref(prior),reusedRules=ref(LAB/'Automation/Evidence/Manufacturing445/native-current.json'),snapshots=ref(E/'snapshots-for-claude.json'),
 engineeringChanges={str(LAB/'Tools/Manufacturing446/WayfarerManufacturing446.inl'):sha(LAB/'Tools/Manufacturing446/WayfarerManufacturing446.inl')},
 gpuVerified=False,installed=False,realWidgetInputVerified=False,personalSaveAccessed=False,
 desktopVersion=441,sourceUnchanged=True,cleanup=ref(E/'cleanup.json'),prompt=ref(E/'claude-prompt.txt'),
 pending=['Merge accepted manufacturing/controller/preview into one ordinary client','720p/1080p: model/material, quote/retry/ready preview and actual Slate input','Cross-process ordinary transaction/flight path using unchanged native core evidence','Publish only after same-client acceptance; retain current desktop until then'])
write(receipt,r);write(E/'review.json',r)
handoff.record(Path(a['package']),a['packageSha256sums'],receipt=receipt)
block=f'''## MAIN447 · UI16 P2 审阅与制造预览接口收口（Codex，2026-11-11）

上轮MAIN446已完成控制器16项和模型原生导入；MAIN441已发布。本轮只验作者P2增量9f90e8e2a1d71589…（19文件/1cd1db22）、20项独立映射探针与两张新增CPU图，旧77/34项、旧图与模型不重做。纯快照适配、原位无限次拒写重试、单一邻近原因和CR298格式采纳，无作者阻断项；冻结包及四标记不动。

工程修两处隔离候选：工期句读取arrivals，缺失不画；预览由中栏小框移到详情区512×384，4:3等比，底部动作区独立。一次27秒编译与{len(native['checks'])}项定向原生补证通过；五份缺图状态输出、Summary制造中472/投入0及安装后0/投入472/余额9050已取到。无需重跑两段完整航行、迁移、既有拒写或全部回归。M1–M13完整结论与输入SHA见ART-UI-16-manufacturing-main447-review.json，交作者索引见Manufacturing447/snapshots-for-claude.json；新快照不是GPU实拍。

本轮正式Source/Content/Config与桌面、编辑器MAIN441保持。制造预览仍在Tools/Manufacturing446/candidate隔离源码及既有原生资产宿主，尚未合普通客户端；没有新的游戏内快照，不以CPU图或编译通过称已安装。后续工程合并后做两档有限代表图与真实旋转缩放/事务恢复，充分通过再发布；不再向Claude索要规则替身或重复页面。

已在聊天告知作者阶段收口与工程接管。给Claude完整说明在Manufacturing447/claude-prompt.txt：P2冻结；五状态和成本补证按路径SHA使用，不单独出包；现阶段没有依赖齐全且有新增收益的美术主要/备用项，不派无意义精修，待实拍有具体问题再另目录处理。N374-01仍留UI11。

隔离宿主已按磁盘恢复清单还原、测试退出；已按正向计划清4个重复模块备份131173221字节（约125MiB），MAIN446相同有效回退与全部唯一证据保留。个人存档完全未访问，Unity和作者源/冻结包未动，无后台等待任务。
'''
for f in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    insert_before(f,'## MAIN446 ·',block,identity='## MAIN447 · UI16 P2 审阅与制造预览接口收口')
print({'nativeChecks':len(native['checks']),'review':str(receipt),'snapshots':len(samples),'desktop':441,'installed':False})

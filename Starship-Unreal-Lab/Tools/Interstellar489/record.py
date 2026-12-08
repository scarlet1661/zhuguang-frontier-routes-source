import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
E=L/'Automation/Evidence/Interstellar489';c=read(E/'native-current.json');out=Path(c['folder']);r=read(out/'entry-result.json')
assert c['passed'] and r['passed']
changed=[];same=[]
for p in (H/'candidate').rglob('*'):
    q=L/'Tools/Interstellar488/candidate'/p.relative_to(H/'candidate')
    if not p.is_file():continue
    (same if q.is_file() and sha(p)==sha(q) else changed).append(str(p.relative_to(H/'candidate')))
assert set(changed)=={'Private\\WayfarerManufacturingPanel.cpp','Private\\WayfarerManufacturing446.inl','Private\\WayfarerClientHUD.cpp','Private\\WayfarerRoutePreview.cpp','Public\\WayfarerRoutePreview.h'}
prior=read(L/'Automation/Evidence/Interstellar488/cleanup-provenance.json');kept={Path(x['retained']).name:x['retained'] for x in prior['files']}
files=[]
for p in (out/'host-rollback').iterdir():
    q=Path(kept[p.name]);assert sha(p)==sha(q)
    files.append(dict(path=str(p),retained=str(q),sha256=sha(p),bytes=p.stat().st_size))
write(E/'cleanup-provenance.json',dict(host=prior['host'],files=files))
s=(L/'Tools/Interstellar487/cleanup.ps1').read_text('utf-8').replace('Interstellar487','Interstellar489').replace('MAIN487','MAIN489')
(H/'cleanup.ps1').write_text(s,encoding='utf-8',newline='\n')
write(E/'review.json',dict(task='MAIN489',status='isolated-player-entry-native-verified',installed=False,gpuVerified=False,
    checks=len(r['checks']),changedFiles=changed,unchangedInheritedFiles=same,candidateHashes=c['candidateHashes'],
    receipt=dict(path=str(out/'entry-result.json'),sha256=sha(out/'entry-result.json')),
    snapshots=dict(path=str(out/'panel-snapshots.json'),sha256=sha(out/'panel-snapshots.json')),
    reused=read(out/'reused-checks.json'),desktopVersion=483,editorVersion=483,
    limits=['Slate compiled only; no actual UI clicks, fonts, screenshots or GPU acceptance',
            'Manufacturing prices and corridor timing remain trial values','Foreign scene/trade and ordinary client release pending'],
    productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,newImages=[]))
block=f'''## MAIN489 · 跃迁核心制造与航道界面入口（Codex，2026-11-12）

Tools/Interstellar489在MAIN488隔离候选上接玩家入口：现有制造列表增加跃迁核心，收益/占位紧邻详情，复用报价/取消/原位失败/安装。核心不冒用冷链模型；制造中按真实工单识别产品，已安装不再报价收费。失败留动作旁，不重复顶部通知。原冷链预览照常，切核心时暂停其渲染。

航行页只在寂静中继/工业港两个端点列出跨星系目标，从实际会话读恢复状态、按船核心与只读/委托守卫。异星系不相减坐标，不显示虚构距离；本星系输出不变。无核心显示“需安装跃迁核心”，非入口港隐藏不可达跨星系项。时长仍为小样28秒，未当作普通量子航程更改。

原生只读{len(r['checks'])}项一次通过，Slate新增分支编译通过；不是界面已实拍或实际点击。模块有无/制造中/旧冷链/只读/无核心/正确入口/远端不可达/停用候选等输出均来自MAIN488真实合成快照，所有读取不写档。事务/保存格式完全未改，按SHA复用MAIN488与MAIN487，不重跑全链。回执Interstellar489/review.json。

生产未接、桌面/编辑器MAIN483。下一步第二星系场景与贸易，再同版Shipping实拍及发布；本轮无新游戏图。普通令牌NullRHI/3动作低优先级、无GPU/窗口/键鼠/个人档访问，宿主已还原。清理仅4个有同SHA副本的回退文件，保留独立档/证据/Unity/作者包。Claude P15任务无变化，不重复派工。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(p,'## MAIN489 · 跃迁核心制造与航道界面入口','## MAIN488 · 制造跃迁核心与按船准入',block+'\n\n')
p=L/'Docs/总体策划.md';raw=p.read_bytes();t=raw.decode('utf-8');a=t.index('**MAIN488当前状态');b=t.index('**MAIN484历史状态',a)
new='**MAIN489当前状态（2026-11-12）**：隔离核心制造/安装/首次跃迁已通过；新增制造与航道界面入口只读原生通过且Slate编译，未实拍。继续接第二星系场景和贸易，再Shipping/GPU发布；阶段4未完成、阶段5未开始。桌面/编辑器MAIN483；P14待P15补灯。见Interstellar489/review.json。\n\n'
md.atomic_write(p,md.crlf(t[:a]+new+t[b:]),expected=raw)
print('MAIN489 read-only entry receipt recorded')

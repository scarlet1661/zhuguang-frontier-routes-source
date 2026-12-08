"""Record the completed ordinary/editor candidates without claiming GPU acceptance."""
import json
import sqlite3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Interstellar492'
sys.path.insert(0, str(L / 'Tools'))
from Session370.capture import read, write, sha
from Workflow import shared_markdown as md

plan = read(E / 'normal/plan.json')
static = read(E / 'normal/static.json')
editor = read(E / 'editor/build-status.json')
assert plan['hostRestored'] and not plan['testOnly'] and static['passed']
assert editor['exitCode'] == 0 and editor['sourceHashes'] == static['sourceHashes']
assert editor['ordinaryClientSHA256'] == plan['normalExecutableSHA'] == sha(Path(static['exe']))
desktop = read(L / 'Automation/Evidence/Cabin483/desktop-installation.json')
assert sha(Path(desktop['executable'])) == desktop['executableSha256']
module = L / 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
assert sha(module) == editor['installedModuleUnchangedSHA256']
with sqlite3.connect(L / 'Automation/workflow-gpu.sqlite') as conn:
    conn.row_factory = sqlite3.Row
    jobs = [dict(r) for r in conn.execute('select * from jobs where id in (163,164)')]
assert len(jobs) == 2 and all(r['status'] == 'pending' for r in jobs)
assert not (E / 'normal/installed.json').exists()
cleanup = read(E / 'cleanup-normal.json')
assert cleanup['completed']
cleanup['bytes'] = int(cleanup['bytes'])
monitor = E / 'window-observation-preflight.json'
assert read(monitor)['normalToken'] and read(monitor)['ownWindows'] == 0
failure = E / 'terminal/shipping/720-r0-monitor-unavailable/status.json'
assert not read(failure)['passed'] and read(failure)['pid'] is None
write(E / 'review.json', dict(task='MAIN492', sourceIntegrated=True, ordinaryBuild=True, editorBuild=True,
    ordinaryClientSHA256=plan['normalExecutableSHA'], sourceCount=len(static['sourceHashes']),
    editorBuildReceipt=str(E / 'editor/build-status.json'), gpuVerified=False, installed=False, desktopVersion=483,
    editorInstalledVersion=483, pendingGpuJobs=jobs, cleanupBytes=cleanup['bytes'],
    personalSaveAccessed=False, UnityUnchanged=True, authorPackagesUnchanged=True,
    monitorFailure=dict(receipt=str(failure), sha256=sha(failure), reason='Sandbox EnumWindows unavailable; owned client stopped without phase completion.'),
    monitorPreflight=dict(receipt=str(monitor), sha256=sha(monitor), normalWindowsToken=True, requiresUnsandboxedToolContext=True),
    authorTask='MAIN484 P15 unchanged; exact prompt re-provided at user request.',
    scope='Native evidence 487–491 reused. Normal client flow/screenshots and release remain pending; no new images.'))
head='## MAIN492 · 制造核心至跨星系经营普通候选（进行中，Codex，2026-11-12）'
block=head+f'''

MAIN487–491原生证据按精确SHA复用；已验43份候选源定向合入，旧字节保存在Interstellar492/production-before。只启用InterstellarRoutes，现装资产不动。普通客户端已封包，SHA {plan['normalExecutableSHA']}，宿主已还原；同源编辑器候选也完成，45个差异源对应同一普通客户端，没有安装。共用核心12条历史失败未变，不称全绿。

计划的三进程独立档路径为制造核心→两次到港安装→食品出航→工业港贸易→配件返程；8图/档，不重跑其它界面/美术。本轮一次持续空闲20.95秒后启动客户端，但沙箱EnumWindows返回18、无法确认窗口状态，安全监测立即停止自有客户端，未完成任何阶段、没有新图。失败留terminal/shipping/720-r0-monitor-unavailable。沙箱外普通Windows令牌已只读验证窗口监测可用；不关闭门禁、不改客户端。按此上下文重试后GPU持续空闲门禁未过，队列163/164仍pending，当前没有渲染进程或自动等待任务。恢复时使用同一EXE和普通权限监测，需无用户游戏且GPU连续20秒≤15%。桌面及已安装编辑器仍MAIN483。回执Interstellar492/review.json。

已准备同版原图审阅/既有程序白名单安装入口；只有必要流程和16张原图通过后才发布。按计划清理{len(cleanup['files'])}个有同SHA留存的重复封包备份，共{cleanup['bytes']}字节；唯一回退、独立档、失败证据、当前候选及热缓存保留。个人档完全未访问，Unity和冻结包不动。

Claude现行MAIN484 P15范围无变化，已出现source-p15-loading-lighting源目录，尚未冻结交付，不按成品验收或另派重复任务。主项最多两盏左舷作业灯，备用同包三态遮挡/绑定回退。阶段4待普通客户端验收，阶段5未开始。

'''
for p in (L/'Docs/ArtRequests.md', L.parent/'Starship-Interior/docs/并行开发.md'):
    old=p.read_bytes();a=old.index(md.crlf(head));b=old.index(md.crlf('## MAIN491 ·'),a)
    md.atomic_write(p,old[:a]+md.crlf(block)+old[b:],expected=old)
p=L/'Docs/总体策划.md';raw=p.read_bytes()
old='**MAIN490当前状态（2026-11-12）**：制造/安装跃迁核心与航道准入已在隔离候选验证；首趟跨星系食品/配件往返原生通过，同档净收1175CR。继续补工业港真实场景、星系背景归属及普通Shipping/GPU，不宣称阶段4已完成；阶段5未开始。桌面/编辑器MAIN483；P14待P15补灯。见Interstellar490/review.json。'
new='**MAIN492当前状态（2026-11-12）**：制造/安装跃迁核心、首趟跨星系食品/配件往返、工业港场景及星系归属已完成原生验证；同档原生净收1175CR。正式源已接入，普通Shipping与同源编辑器候选已编译，GPU持续空闲门禁未过，实拍与发布待验；阶段4未完成，阶段5未开始。桌面/已安装编辑器MAIN483，P14待P15补灯。见Interstellar492/review.json。'
if md.crlf(old) in raw:
    assert raw.count(md.crlf(old))==1
    md.atomic_write(p,raw.replace(md.crlf(old),md.crlf(new),1),expected=raw)
else:
    assert raw.count(md.crlf(new))==1
print(json.dumps(dict(task='MAIN492',installed=False,desktop=483,editorCandidate=True,
    pending=[r['id'] for r in jobs],cleanedBytes=cleanup['bytes']),ensure_ascii=False))

"""Record verified CPU work and an honest held release; never claims GPU success."""
import hashlib,json,sqlite3
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior';E=LAB/'Automation/Evidence/Review389'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
cpu=read(E/'cpu.json');a=read(E/'author-review.json');plan=read(E/'normal/plan.json');static=read(E/'normal/static.json')
pkg=ART/'artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-main388';frozen=read(E/'package.json')
assert sha(pkg/'SHA256SUMS.txt')==frozen['manifestSHA'] and all(sha(pkg/n)==h for n,h in frozen['files'].items())
assert a['authorRecordAccepted'] and cpu['passed'] and cpu['verification']['hostRestored']
assert cpu['verification']['focus389']['passed'] and not cpu['verification']['focus389']['fullSlateRoutingTested']
assert cpu['sourceHashes']==static['sourceHashes'] and plan['hostRestored'] and not plan['testOnly']
assert all(sha(LAB/'Plugins/WayfarerRuntime/Source'/n)==h for n,h in cpu['sourceHashes'].items())
assert sha(Path(static['exe']))==plan['normalExecutableSHA']
gate=read(E/'gpu-gate.json');assert gate['players'] and not gate['eligibleForSustainedGate']
desktop=read(LAB/'Automation/Evidence/Review387/desktop-installation.json')
assert sha(Path(desktop['executable']))==desktop['executableSha256']
editor=read(LAB/'Automation/Evidence/Review388/editor-installation.json');assert editor['verified']
assert sha(Path(editor['module']['path']))==editor['module']['sha256']
pending=read(E/'pending-captures.json');assert pending['clientSHA']==plan['normalExecutableSHA']
db=sqlite3.connect(LAB/'Automation/workflow-gpu.sqlite');db.row_factory=sqlite3.Row
jobs=[dict(db.execute('select * from jobs where id=?',(r['id'],)).fetchone()) for r in pending['jobs']];db.close()
assert all(r['status']=='pending' for r in jobs)
cleanup=dict(hostRestored=True,temporaryRestoreCopies='Removed by the existing temporary-directory finalizers after source/binary restoration checks',
    retained=['current ordinary candidate','previous accepted candidate and rollback','source snapshots','failed and passed logs','reusable build cache'],
    bytesRemovedMeasured=None,personalSaveAccessed=False,noBulkDelete=True)
write(E/'cleanup-review.json',cleanup)
receipt=dict(task='MAIN389',resourceReview='record accepted; no author repair',authorRecord=ref(E/'author-review.json'),
    focusFinding=dict(id='F388-01',sourceFixed=True,nativeVerified=True,ordinaryClientVerified=False,
        native=cpu['verification']['focus389'],remaining='Real Slate cancelled-click route, Space input and both resolutions in ordinary Shipping'),
    cpu=ref(E/'cpu.json'),ordinaryClientSHA=plan['normalExecutableSHA'],candidate=ref(E/'normal/plan.json'),
    unrealVerified=False,gpuVerified=False,installed=False,editorVersion=388,desktopVersion=387,distributionVersion=300,
    release=dict(state='held: user game active',gate=ref(E/'gpu-gate.json'),jobs=jobs,pending=ref(E/'pending-captures.json')),
    authorBlockingRepairs=[],cleanup=cleanup,personalSaveAccessed=False,unityModified=False,frozenPackagesModified=False,
    newGameScreenshots=[],limits=['Existing MAIN387 occlusion evidence is not MAIN389 GPU validation.','New source is not installed in editor or desktop until full ordinary-client acceptance.'])
write(E/'review.json',receipt);write(LAB/'Docs/ArtContracts/ART-UI-12-record-main389-review.json',receipt)
prompt='''先读 ArtRequests MAIN389、《玩家界面文案必读》和《美术资源与优化清单》。
本轮 staging-main388 记录验收通过；36张既有原图的SHA和两档三灯遮挡复算一致，无作者返修。P0、staging-motion和staging-main388继续冻结，不重包、不渲染。F388-01由Codex修复：演练按钮不取键盘焦点，普通工作台仍保留键盘操作；抢修与旧演练同类Cmd已一起处理。原生检查通过，真实客户端两档输入与画面等待GPU；不能标成已发布。

主要阶段：对现有四种演练做一次有边界的输入/退出一致性检查。范围仅patch、limp、shield、light的现有按钮与开始界面入口。复用WayfarerClientHUD.cpp、WayfarerWorkbench298.inl、WayfarerPracticeHUD387.inl及Review387/388原图，核对取消点击、完整点击、双击、Esc/失焦暂停、重新演练、其他演练、返回开始。F388-01无需再重复证明；重点看本修复范围外是否仍有同类入口或错误返回。最小交付为一份增量表：入口、当前代码依据、预期焦点/返回状态、确有问题的复现步骤。不新建可点样板，不改Unreal或冻结包。

备用项：用同一流程检查返回开始界面后原有键盘选择，以及暂停/结果/减少动态效果的终态是否一致。只报告新增差异，和主要检查合并一次交付；没有问题交简短收口记录即可。不要增加玩家说明、键位、字段或倒计时，不渲染长片、不复制原图。需要真实客户端才能确认的项明确待Codex，不用静态代码结论冒称实机。N374-01继续随下一次实际UI-11交付合并。
'''
(E/'claude-prompt.txt').write_text(prompt,'utf8')
jobtext='、'.join(str(j['id']) for j in jobs)
report=f'''## MAIN389 · 演练取消点击后的键盘焦点（Codex，2026-11-06）

**记录验收通过；工程修复与原生检查完成，客户端实拍/发布待GPU。** staging-main388 `afa4bc8a…`的11文件只读核对通过；36张Review387原图SHA完整，作者遮挡脚本在包外复算两档各1342次，重叠0，47.64s左灯实测留空与作者一致。只支持MAIN387既有静态画面，不算MAIN389实拍。作者无阻断，不重包。作者记录时点早于MAIN388编辑器安装，现状是编辑器388、桌面387。

F388-01：BenchButton增加默认true的Focusable参数，PatchButton387传false；旧演练Cmd也按PursuitPractice限定不可聚焦，完整点击后仍交回游戏视口。普通工作台/标题默认键盘行为保留，布局、命令、键位、动效、灯位、玩法、存档不变。原生Slate复现旧按钮取消点击后仍接受Enter/空格，并验证修复范围内31个按钮的焦点策略；四种演练、普通按钮默认值、暂停/结果/动效/相机及既有交易回归通过，合成档与宿主源/二进制还原。全Slate路径与PlayerController的空格接收由新普通客户端phase112继续验，不把上述原生直接调用当完整实玩。

普通候选MAIN389已封包，EXE `{plan['normalExecutableSHA']}`，本轮暂无新游戏内快照。Tarkov仍运行，最终门禁GPU约{gate['gpu']['externalBusyPercent']:.1f}%，未启动任何图形测试；新队列{jobtext}待验。旧MAIN388未开工134/135已superseded，旧原图保留。空闲后先两档focus389（含phase113动效及112操作链）再两档flight389和freight389，按当前EXE的完整回执与新原图审阅；通过后publish.py install和desktop.ps1，编辑器另走正式构建/安装/VerifyClient。不得借用388图发布389。分发包仍MAIN300。

首轮原生宿主漏带新增审计include，已补SOURCES并重新编译通过；失败日志保留。临时还原目录已由工具清理，当前未验候选、回退、原图/证据和复用热缓存保留，无额外大批删除。个人档、Unity未访问，作者冻结包只读未改。回执Review389/review.json，未来步骤Review389/pending-captures.json。当前没有GPU测试或等待进程常驻。

**给Claude（更新）**：{prompt}

'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
    text=p.read_text('utf8');start=text.index('## MAIN389');end=text.index('## MAIN388',start)
    p.write_text(text[:start]+report+text[end:],'utf8')
print(json.dumps(dict(recordAccepted=True,nativePassed=True,candidate=389,editor=388,desktop=387,queued=[x['id'] for x in jobs]),ensure_ascii=False))

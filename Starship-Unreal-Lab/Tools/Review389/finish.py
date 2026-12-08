"""Close MAIN389 only after same-binary graphics, freight, editor and desktop checks."""
import hashlib,json,sqlite3
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior';E=LAB/'Automation/Evidence/Review389'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
cpu=read(E/'cpu.json');editor=read(E/'editor-installation.json');desktop=read(E/'desktop-installation.json');installed=read(E/'normal/installed.json')
assert cpu['passed'] and editor['verified'] and editor['installed'] and editor['version']==389
assert desktop['programUpdated'] and desktop['version']==389 and installed['installed'] and installed['version']==389
digest=desktop['executableSha256'];assert sha(Path(desktop['executable']))==digest
assert digest==read(E/'normal/plan.json')['normalExecutableSHA']
assert editor['sourceHashes']==cpu['sourceHashes']==read(E/'normal/static.json')['sourceHashes']
assert all(sha(LAB/'Plugins/WayfarerRuntime/Source'/k)==v for k,v in cpu['sourceHashes'].items())
assert sha(Path(editor['module']['path']))==editor['module']['sha256']
for n in ('flow','flight720','flight1080'):
 r=read(E/f'normal/{n}.json');assert r['passed'] and r['pid'] is None and r['sha256']==digest
 assert not any(r.get(k,False) for k in ('nativeWindows','osInput','personalSaveAccessed'))
for n,count in (('visual-review',64),('flight-visual-review',6)):
 r=read(E/f'normal/{n}.json');assert r['passed'] and r['sha256']==digest and len(r['images'])==count
 assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
focus=[]
for h in (720,1080):
 for phase,count in ((112,18),(113,14)):
  m=read(E/f'terminal/shipping/{h}/phase-{phase}.json')['presentationMetrics']
  assert m['passed'] and m['inputPassed'] and m['normalSessionUnchanged'] and len(m['samples'])==count
  if phase==112:
   f=m['focus389'];assert f['passed'] and f['focusNotButton'] and f['spaceReceivedByController'] and f['copiedManualStatePitchesUp']
   focus.append(dict(height=h,result=f,receipt=ref(E/f'terminal/shipping/{h}/phase-112.json')))
package=read(E/'package.json');pkg=ART/'artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-main388'
assert sha(pkg/'SHA256SUMS.txt')==package['manifestSHA'] and all(sha(pkg/n)==h for n,h in package['files'].items())
cleanup=read(E/'cleanup-review.json');assert cleanup['completed'] and not cleanup['personalSaveAccessed']
pending=read(E/'pending-captures.json');db=sqlite3.connect(LAB/'Automation/workflow-gpu.sqlite');db.row_factory=sqlite3.Row
jobs=[dict(db.execute('select * from jobs where id=?',(r['id'],)).fetchone()) for r in pending['jobs']];db.close()
assert all(j['status']=='passed' and j['hash']==digest for j in jobs),jobs
pending.update(state='completed',graphicalTestStarted=True,graphicalTestCompleted=True,desktopUpdated=True,editorUpdated=True,activeTests=False,originals=ref(E/'originals-for-claude.json'),jobs=jobs)
write(E/'pending-captures.json',pending)
installation=dict(task='MAIN389',installed=True,module=editor['module'],editorBuild=editor['build'],backup=editor['backup'],checks=dict(VerifyClient=editor['verification']),desktopReceipt=ref(E/'desktop-installation.json'),shippingExeSHA256=digest,cleanup=cleanup,personalSaveAccessed=False)
write(E/'installed-final.json',installation)
limits=read(E/'normal/visual-review.json')['scope']+read(E/'normal/flight-visual-review.json')['scope']
limits+=['取消点击使用实际Slate事件路由；空格实际到达PlayerController，上升方向另在复制的演练物理状态验证，不冒称人工按键飞行。']
receipt=dict(task='MAIN389',resourceReview='record accepted; engineering focus fix accepted and published',authorRecord=ref(E/'author-review.json'),focusFinding=dict(id='F388-01',sourceFixed=True,nativeVerified=True,ordinaryClientVerified=True,results=focus,remaining=None),cpu=ref(E/'cpu.json'),ordinaryClientSHA=digest,unrealVerified=True,gpuVerified=True,installed=True,editorVersion=389,desktopVersion=389,distributionVersion=300,release=dict(state='installed',jobs=jobs,pending=ref(E/'pending-captures.json')),authorBlockingRepairs=[],cleanup=cleanup,personalSaveAccessed=False,unityModified=False,frozenPackagesModified=False,screenshotIndex=ref(E/'originals-for-claude.json'),installation=ref(E/'installed-final.json'),limits=limits)
old=E/'review.json';prior=E/'review-before-release.json'
if old.exists() and not prior.exists():prior.write_bytes(old.read_bytes())
write(old,receipt);write(LAB/'Docs/ArtContracts/ART-UI-12-record-main389-review.json',receipt)
prompt='''先读 ArtRequests MAIN389、《玩家界面文案必读》和《美术资源与优化清单》。

本轮结论：F388-01 已由工程修复，普通 Shipping 的720p/1080p取消点击→Enter/空格、暂停/结果、动效及货运/航行回归通过，桌面与编辑器均已更新MAIN389。staging-p0、staging-motion、staging-main388保持冻结，无作者阻断，不重包不重渲。原图唯一入口：Starship-Unreal-Lab/Automation/Evidence/Review389/originals-for-claude.json，逐路径与SHA引用，不复制。hud-*为脚本驱动实际客户端操作链；motion-*为合成阶段时序探针，不能当人工连续游玩。

主要阶段（UI-12收口）：核对patch、limp、shield、light四种现有演练与开始界面的输入/退出一致性。复用当前WayfarerClientHUD.cpp、WayfarerWorkbench298.inl、WayfarerPracticeHUD387.inl和上述原图；范围仅取消点击、完整点击、双击、Esc/失焦、重开、其他演练、返回开始。F388-01无需重复证明，重点找修复范围外遗漏或错误返回。只交一份增量表：入口、当前代码出处、预期焦点/返回状态、可复现差异和最小修法。旧演练无同版实拍就标待工程，不拼图冒充。若上一轮已完成此表，只更新本次新增事实，不重做。

备用项：同一路径的开始界面键盘选择、暂停/结果/减少动态终态核对。和主要阶段合并一次交付，只报新增差异；无问题即简短收口。不要新建可点样板、说明段落、命令、键位、字段、倒计时或模型，不渲染长片，不改Unreal、Unity、存档及冻结包。遇到缺实际状态仅列缺口，其余继续；没有实质问题就停止，不为保持忙碌造任务。N374-01随下一次实际UI-11交付合并。
'''
(E/'claude-prompt.txt').write_text(prompt,'utf8')
report=f'''## MAIN389 · 演练取消点击后的键盘焦点（Codex，2026-11-06）

**完成：桌面与编辑器均已更新MAIN389。** F388-01修复仅令演练按钮不取键盘焦点；普通工作台和开始界面的键盘操作保持。旧演练Cmd一起限定处理，布局、命令、键位、动效、灯位、玩法和存档格式不变。作者staging-main388记录11文件只读核对及既有36张原图/两档1342次遮挡复算通过；无作者返修，不改冻结包。

普通Shipping `{digest}` 两档实际Slate按下→移出→松开后，Enter与空格均未执行取消的命令；空格实际到达PlayerController并释放，复制演练物理状态验证上升方向。原生检查覆盖31个按钮与四种演练；实际客户端抢修演练两档各18张操作链+14张时序图已逐张审阅，双击、Esc/失焦暂停、重开/返回、进入/错过接应区、减少动态和恢复不补播通过。64张原图/SHA见Review389/originals-for-claude.json。它们是无窗口普通客户端、独立档的脚本驱动实拍，不称人工连续驾驶；motion-*及受阻为明确合成探针。

两档正常航行定向截图及跨进程货运/维修/重进通过，航行夹具为加速模拟，不称自然航时或帧率基准。队列136–140全部完成；旧388队列134/135已被389取代，不再续跑。正式编辑器重新构建、安装并通过VerifyClient。桌面程序白名单替换后逐项哈希核对，快捷方式目标及原UserDir参数不变；保留387程序回退。分发ZIP仍MAIN300，本轮未重做。

个人存档及Unity未访问；作者包工作区SHA不变。已清理{cleanup['bytesRemoved']/1024**3:.2f} GiB过时MAIN388程序副本，只删静态白名单文件，旧原图、日志、合成档、源码和现用/回退程序保留。发布前1080p一次资源门禁等待后复试通过；首轮原生缺审计include的失败日志继续保留。当前无测试常驻。正式回执Review389/review.json，安装Review389/installed-final.json。

**给Claude（更新）**：{prompt}

'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
 t=p.read_text('utf8');a=t.index('## MAIN389');b=t.index('## MAIN388',a)
 p.write_text(t[:a]+report+t[b:],'utf8')
p=LAB/'Docs/美术资源与优化清单.md';t=p.read_text('utf8')
heading='## MAIN389 演练焦点与发布收口'
assert heading not in t
t+='\n'+heading+'\n\n桌面/编辑器MAIN389已发布，包含UI-12静态布局、局部动效和F388-01取消点击焦点修复。两档实际客户端输入/画面及货运航行回归通过，原图Review389/originals-for-claude.json。MAIN388待发布记录由本条取代；作者冻结包无返修。后续只做已限定四种演练输入/退出一致性主任务及开始界面键盘终态备用，一次增量交付，无新问题即收口，不重复渲染。\n'
p.write_text(t,'utf8')
print(json.dumps(dict(task='MAIN389',desktop=389,editor=389,sha256=digest,removedGiB=cleanup['bytesRemoved']/1024**3),ensure_ascii=False))

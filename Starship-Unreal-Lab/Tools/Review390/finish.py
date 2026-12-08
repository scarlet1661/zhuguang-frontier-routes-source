"""Publish the verified receipt, without touching frozen author packages."""
import hashlib,json,sqlite3
from pathlib import Path
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior';E=L/'Automation/Evidence/Review390'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
cpu=read(E/'cpu.json');editor=read(E/'editor-installation.json');desktop=read(E/'desktop-installation.json');installed=read(E/'normal/installed.json')
assert cpu['passed'] and editor['verified'] and editor['installed'] and editor['version']==390
assert desktop['programUpdated'] and desktop['version']==390 and installed['installed'] and installed['version']==390
digest=desktop['executableSha256'];assert sha(Path(desktop['executable']))==digest==read(E/'normal/plan.json')['normalExecutableSHA']
assert editor['sourceHashes']==cpu['sourceHashes']==read(E/'normal/static.json')['sourceHashes']
assert all(sha(L/'Plugins/WayfarerRuntime/Source'/k)==v for k,v in cpu['sourceHashes'].items())
for n in ('flow','flight720','flight1080'):
 r=read(E/f'normal/{n}.json');assert r['passed'] and r['pid'] is None and r['sha256']==digest
 assert not any(r.get(k,False) for k in ('nativeWindows','osInput','personalSaveAccessed'))
for n,count in (('visual-review',82),('flight-visual-review',6)):
 r=read(E/f'normal/{n}.json');assert r['passed'] and r['sha256']==digest and len(r['images'])==count
 assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
for h in (720,1080):
 for phase,count in ((112,18),(114,23)):
  m=read(E/f'terminal/shipping/{h}/phase-{phase}.json')['presentationMetrics']
  assert m['passed'] and m['inputPassed'] and m['normalSessionUnchanged'] and len(m['samples'])==count
  if phase==112:assert m['focus389']['passed'] and m['focus389']['spaceReceivedByController']
pkg=A/'artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-main389r1';p=read(E/'package.json')
assert sha(pkg/'SHA256SUMS.txt')==p['manifestSHA'] and all(sha(pkg/n)==h for n,h in p['files'].items())
pending=read(E/'pending-captures.json');db=sqlite3.connect(L/'Automation/workflow-gpu.sqlite');db.row_factory=sqlite3.Row
jobs=[dict(db.execute('select * from jobs where id=?',(r['id'],)).fetchone()) for r in pending['jobs']];db.close()
assert all(j['status']=='passed' and j['hash']==digest for j in jobs)
cleanup=read(E/'cleanup-review.json');assert cleanup['completed'] and not cleanup['personalSaveAccessed']
extra=read(E/'cleanup-extra-review.json');assert extra['completed'] and not extra['personalSaveAccessed']
cleanup=dict(cleanup,extra=extra,totalBytesRemoved=cleanup['bytesRemoved']+extra['bytesRemoved'])
pending.update(state='completed',graphicalTestStarted=True,graphicalTestCompleted=True,desktopUpdated=True,editorUpdated=True,activeTests=False,originals=ref(E/'originals-for-claude.json'),jobs=jobs);write(E/'pending-captures.json',pending)
limits=read(E/'normal/visual-review.json')['scope']+read(E/'normal/flight-visual-review.json')['scope']
receipt=dict(task='MAIN390',authorPackage=ref(pkg/'SHA256SUMS.txt'),accepted=True,findings={k:dict(fixed=True,nativeVerified=True,ordinaryClientVerified=True) for k in ('F389-01','F389-02','F389-03')},cpu=ref(E/'cpu.json'),ordinaryClientSHA=digest,unrealVerified=True,gpuVerified=True,installed=True,editorVersion=390,desktopVersion=390,distributionVersion=300,desktopReceipt=ref(E/'desktop-installation.json'),editorReceipt=ref(E/'editor-installation.json'),screenshotIndex=ref(E/'originals-for-claude.json'),authorBlockingRepairs=[],personalSaveAccessed=False,unityModified=False,frozenPackagesModified=False,cleanup=cleanup,limits=limits)
write(E/'review.json',receipt);write(E/'installed-final.json',receipt);write(L/'Docs/ArtContracts/ART-UI-12-input-main390-review.json',receipt)
prompt=(E/'claude-prompt.txt').read_text('utf8')
report=f'''## MAIN390 · 开始界面与旧演练输入收口（Codex，2026-11-07）

**完成：桌面和编辑器均已更新 MAIN390。** staging-main389r1 原包9文件只读校验通过，作者两份源码检查在修改前复跑一致。F389-01/02/03 全部由工程修复，无作者返修，不重出冻结包。

开始界面鼠标按下即同步描边，取消点击不会执行；Enter/空格执行当前可见选中项。旧演练和开始界面吞掉双击第二次按下，避免落到重建后的动作；普通工作台的键盘可达性不变。旧演练暂停只覆盖进行中，结束结果保持；暂停和结果中的配平/全推/转艉/转舷禁用。不改命令、布局、玩法数值和存档格式。

原生反例和修复对照、6个标题选项、16组动作状态及既有呈现/交易回归通过。首轮Shipping实测发现静态Enabled在自然结束/失焦时不刷新；补充以动作可用性改变触发旧窗格更新后重验。失败证据保留在Review390/terminal-r1与normal-r1，不计通过。普通 Shipping `{digest}` 在720p/1080p各跑23帧标题/旧演练连续输入与18帧抢修链；82张同版原图及SHA见Review390/originals-for-claude.json。测试使用实际Slate事件路由，无OS键鼠；旧演练结果由加速模拟到达，受阻为标注探针，不称人工连续驾驶。两档航行定向画面及跨进程货运/维修/重进通过。所有当前哈希队列完成，未遗留测试进程。

普通客户端程序白名单安装后逐项核对，桌面快捷方式及原存档参数不变，保留MAIN389回退。编辑器重新构建、安装并通过VerifyClient；分发ZIP仍MAIN300。按已核对的清单清理过时MAIN389、失败390候选程序和两次已完成编辑器构建的Intermediate，共约{cleanup['totalBytesRemoved']/1024**3:.2f}GiB；原图/源码/日志/独立档/回退保留。个人存档与Unity未访问或修改，作者冻结包只读未改。回执Review390/review.json。

**给Claude（更新）**：
{prompt}

'''
for f in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
 t=f.read_text('utf8');a=t.index('## MAIN390');b=t.index('## MAIN389',a);f.write_text(t[:a]+report+t[b:],'utf8')
f=L/'Docs/美术资源与优化清单.md';t=f.read_text('utf8');assert '## MAIN390 输入收口' not in t
f.write_text(t+'\n## MAIN390 输入收口\n\nF389-01/02/03已在普通客户端两档验证并更新桌面/编辑器；UI-12原包冻结，无作者返修。原图Review390/originals-for-claude.json。输入记录按实拍一次收口，不重建页面或长片；下阶段与备用的边界见ArtRequests MAIN390。\n','utf8')
print(json.dumps(dict(task='MAIN390',desktop=390,editor=390,sha256=digest),ensure_ascii=False))

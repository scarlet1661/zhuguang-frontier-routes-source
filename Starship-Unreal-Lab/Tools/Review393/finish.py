"""Publish only a completely verified ordinary-client/editor installation receipt."""
import hashlib,json,sqlite3
from pathlib import Path
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior';E=L/'Automation/Evidence/Review393'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
cpu=read(E/'cpu.json');editor=read(E/'editor-installation.json');desktop=read(E/'desktop-installation.json');installed=read(E/'normal/installed.json')
assert cpu['passed'] and editor['verified'] and editor['installed'] and editor['version']==393
assert desktop['programUpdated'] and desktop['version']==393 and installed['installed'] and installed['version']==393
digest=desktop['executableSha256'];assert sha(Path(desktop['executable']))==digest==read(E/'normal/plan.json')['normalExecutableSHA']
assert editor['sourceHashes']==cpu['sourceHashes']==read(E/'normal/static.json')['sourceHashes']
assert all(sha(L/'Plugins/WayfarerRuntime/Source'/k)==v for k,v in cpu['sourceHashes'].items())
for n in ('flow','flight720','flight1080'):
 r=read(E/f'normal/{n}.json');assert r['passed'] and r['pid'] is None and r['sha256']==digest
 assert not any(r.get(k,False) for k in ('nativeWindows','osInput','personalSaveAccessed'))
for n,count in (('visual-review',84),('flight-visual-review',6)):
 r=read(E/f'normal/{n}.json');assert r['passed'] and r['sha256']==digest and len(r['images'])==count
 assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
for h in (720,1080):
 for phase,count in ((112,18),(114,24)):
  m=read(E/f'terminal/shipping/{h}/phase-{phase}.json')['presentationMetrics']
  assert m['passed'] and m['inputPassed'] and m['normalSessionUnchanged'] and len(m['samples'])==count
  if phase==112:assert m['focus389']['passed'] and m['focus389']['spaceReceivedByController']
pkg=A/'artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/candidate-legacy-p0';p=read(E/'package.json')
assert sha(pkg/'SHA256SUMS.txt')==p['manifestSHA'] and all(sha(pkg/n)==h for n,h in p['files'].items())
pending=read(E/'pending-captures.json');db=sqlite3.connect(L/'Automation/workflow-gpu.sqlite');db.row_factory=sqlite3.Row
jobs=[dict(db.execute('select * from jobs where id=?',(r['id'],)).fetchone()) for r in pending['jobs']];db.close()
assert all(j['status']=='passed' and j['hash']==digest for j in jobs)
cleanup=read(E/'cleanup-review.json');assert cleanup['completed'] and not cleanup['personalSaveAccessed']
pending.update(state='completed',graphicalTestStarted=True,graphicalTestCompleted=True,desktopUpdated=True,editorUpdated=True,activeTests=False,originals=ref(E/'originals-for-claude.json'),jobs=jobs);write(E/'pending-captures.json',pending)
limits=read(E/'normal/visual-review.json')['scope']+read(E/'normal/flight-visual-review.json')['scope']
receipt=dict(task='MAIN393',authorPackage=ref(pkg/'SHA256SUMS.txt'),accepted=True,
 scope=['light','shield','limp'],cpu=ref(E/'cpu.json'),ordinaryClientSHA=digest,
 unrealVerified=True,gpuVerified=True,installed=True,editorVersion=393,desktopVersion=393,distributionVersion=300,
 desktopReceipt=ref(E/'desktop-installation.json'),editorReceipt=ref(E/'editor-installation.json'),screenshotIndex=ref(E/'originals-for-claude.json'),
 authorBlockingRepairs=[],personalSaveAccessed=False,unityModified=False,frozenPackagesModified=False,cleanup=cleanup,limits=limits,
 nextAuthorContract=ref(L/'Docs/ArtContracts/ART-UI-12-remaining-variants-main393.json'))
write(E/'review.json',receipt);write(E/'installed-final.json',receipt);write(L/'Docs/ArtContracts/ART-UI-12-compact-panes-main393-review.json',receipt)
prompt=(E/'claude-prompt.txt').read_text('utf8')
report=f'''## MAIN393 · 三种旧演练紧凑界面接入（Codex，2026-11-07）

**完成：轻载、艉盾、带伤脱离的紧凑界面已接入，桌面及编辑器均更新 MAIN393。** 作者candidate-legacy-p0的40文件只读清单一致；7039项CPU浏览器检查复跑，18张作者两档设计图审阅，无作者阻断。冻结包未改，原包标记保持不变，工程验收状态记本回执。

进行中只留状态、真实读数与当前动作；换演练和退出集中到暂停/结果卡，全部旧入口保留。暂停禁用姿态/推力，结果不再显示动作且优先于暂停；读数单次共享快照、连续变化不重建界面。复用已修的非焦点按钮、双击保护和完整点击归还视口。命令、玩法数值、存档格式、patch及其它七种旧布局未改变。

MAIN392只读适配器及MAIN393实际控件原生验证通过：状态优先、216项实际命令守卫、9000步配对回放、数值刷新/焦点/旧入口与交易回归。第一次393编译期间本轮仍在完善Shipping审计，源码身份保护正确拒绝计入发布；首轮720p新布局24帧通过，但旧抢修审计仍从运行页切演练，未生成结束回执。已改走真实暂停菜单再进入/返回，不放松断言；稳定最终源码与客户端重新验证通过。失败证据保留terminal-r1/normal-r1，宿主恢复有回执。

普通Shipping `{digest}` 两档各24张标题/三演练实际Slate操作原图和18张抢修链，共84张；原图路径及SHA在Review393/originals-for-claude.json。取消点击后Enter/空格、双击、Esc/失焦、暂停/结果、退出返回与正常货运档保持通过；轻载结果由实际模拟完成，不再用作者推导代替。已逐张通过接触表与关键原尺寸审阅，正式航行两档6张定向截图与跨进程货运/维修/重进通过。脚本驱动客户端、加速到达结果，不称人工全程驾驶或性能基准；受阻探针仍有明确标注。

桌面按静态程序白名单更新，快捷方式目标与原存档参数不变，MAIN390回退保留；编辑器重建/安装/VerifyClient通过。分发ZIP仍MAIN300。清理过时独立390、首轮393候选程序和本轮已结束编辑器构建缓存约{cleanup['bytesRemoved']/1024**3:.2f} GiB，保留源码、冻结资源、所有验收原图/日志、合成档、热缓存和回退。个人存档与Unity未访问，未操作OS键鼠/可见窗口；本轮任务结束，无常驻测试。

**给Claude（更新）**：
本轮无作者返修；实际原图用Review393/originals-for-claude.json按路径与SHA引用，勿复制重包。以下主要阶段取代已由candidate-legacy-p0覆盖的重复状态核对。

{prompt}

'''
for f in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
 t=f.read_text('utf8');a=t.index('## MAIN393');b=t.index('## MAIN392',a);f.write_text(t[:a]+report+t[b:],'utf8')
p=L/'Docs/美术资源与优化清单.md';t=p.read_text('utf8')
t=t.replace('桌面保持MAIN390；MAIN393已只读验收candidate-legacy-p0并接入三种紧凑界面源码，普通客户端两档实拍与发布正在验收','MAIN393三种紧凑界面两档实拍通过并更新桌面/编辑器；下一完整阶段为其余七种现有演练的差异模板，边界见MAIN393契约')
p.write_text(t,'utf8')
print(json.dumps(dict(task='MAIN393',desktop=393,editor=393,sha256=digest,originals=84),ensure_ascii=False))

"""Record the completed ordinary build without promoting pending visual checks."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold474';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,shared_markdown as md
def ref(p):return dict(path=str(p),sha256=sha(p))
build=read(O/'plan.json');static=read(O/'static.json');scope=read(O/'acceptance-plan.json')
assert build['hostRestored'] and not build['testOnly'] and build['version']==474
assert sha(Path(static['exe']))==build['normalExecutableSHA']
assert static['sourceHashes']==scope['sourceHashes']==plan.source_hashes()
overlay=read(L/'Tools/Cold473/overlay.json');s=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert all(sha(s/x['path'])==x['candidateSHA256'] for x in overlay['files'])
gate=read(E/'gpu-before-capture.json');assert not gate['eligibleForSustainedGate']
assert not (E/'terminal').exists(),'Review actual captures before updating this CPU-only result'
prior=L/'Automation/Evidence/Vessel464/desktop-installation.json';desktop=read(prior)
assert desktop['version']==464 and sha(Path(desktop['executable']))==desktop['executableSha256']
clean=read(E/'cleanup.json');assert clean['completed'] and clean['bytes']==489100233
pending=dict(task='MAIN474',status='ordinary-build-ready-gpu-deferred',version=474,
    client=ref(Path(static['exe'])),capturePlan=ref(O/'capture-plan.json'),
    commands=['python -X utf8 -B Tools/Cold474/capture.py 720','python -X utf8 -B Tools/Cold474/capture.py 1080'],
    scope='Same independent loaded cold campaign, real clearance and C/X/pause; limited checkpoint reopen, delivery refusal/retry, actual unloading and settled reopen.',
    imagesPerResolution=3,alreadyAccepted='MAIN473 native voyage/migration/core comparison; do not rerun. P7/P8/P9 are not included.',
    releaseGate='Inspect all six current-client originals; bind current receipts with Workflow/acceptance.py; install through planned_release.py using current desktop receipt. Do not publish before those checks pass.',
    previousProgramReceipt=desktop['programReceipt'],personalSaveAccessed=False)
write(E/'pending-captures.json',pending)
write(E/'review.json',dict(task='MAIN474',status=pending['status'],sourceIntegrated=True,ordinaryBuilt=True,
    actualClientVerified=False,gpuVerified=False,installed=False,editorBinaryUpdated=False,desktopVersion=464,
    build=ref(O/'plan.json'),static=ref(O/'static.json'),integration=ref(E/'source-integration.json'),
    acceptedNative=ref(L/'Automation/Evidence/Cold473/review.json'),sourceFiles=20,auditSourceFiles=2,
    knownPriorCoreFailures=12,newCoreFailures=0,
    gate=ref(E/'gpu-before-capture.json'),cleanup=ref(E/'cleanup.json'),pending=ref(E/'pending-captures.json'),
    desktopUnchanged=ref(prior),images=[ref(E/n) for n in ('native-navigation-change.png','native-cold-protection.png')],
    imageType='CPU explanation of reused native measurements, not game captures or new runtime tests.',
    buildAttempt='First pre-host attempt could not query CIM inside sandbox. Existing builder rerun as ordinary user outside that sandbox; no UAC/admin token and no graphics.',
    protections=dict(personalSaveAccessed=False,unityChanged=False,frozenPackageChanged=False,sharedMaterialChanged=False),
    noTasksLeftRunning=True))
text='''## MAIN474 · 雪鸮备用冷却普通客户端已封包，实拍待空闲（Codex，2026-11-11）

MAIN473已验20文件接入主工程，逐文件旧源保留Cold474/production-before；另加2个审计源文件，仅显式独立验收入口启用。普通Shipping MAIN474封包成功（SHA 1130568bd3f6382c8cb32a0a89832ede77480a4f6b75e1db8d6ac6120a0f761e），编译/烘焙/静态清单通过，宿主恢复。初次启动前沙箱CIM查询被拒，未改宿主；普通用户环境下沿用既有封包器完成，不提升Windows管理员权限。当前产品源逐项等于MAIN473原生20文件候选；复用整趟12U冷链、X/C/暂停、拒写重试/重进、schema22/envelope31迁移和185历史状态结果，12条既有核心失败保留，无新增失败，不称全绿。

实拍脚本Tools/Cold474/capture.py已就绪：同一独立已装12U冷链档经实际C启明离港、主冷却故障、备用接管、常规进近75%位移与速度，X刹停/C恢复及暂停；跨进程续航至远望，实际交付按钮拒写/原位重试与真实货梯卸货，再次重进。每档仅3图（限速进近/恢复导航/到港账本），真实净空入口、不改碰撞，内部加速模拟和固定观察点不称人工驾驶。此路径已编译，尚未实际运行；pending-captures.json记明普通包身份和续验入口。

封包后门禁检测NIKKE PID30160、GPU18.088%，未启动图形客户端，桌面与编辑器仍MAIN464 r3。当前桌面EXE哈希已核对未变，原存档参数保持，PlayerData完全未访问。通过同版六图和跨进程流程后才安装；不用CPU图替代。附两张MAIN473原生数据说明（非实拍），没有新增运行测试。P9仅备用不导入，P7/P8仍等待独立画面，不混入本包。

已按Plan→审路径/SHA→Apply清除1959个完全重复的宿主备份489100233字节（约466MiB），同SHA原件保留Vessel464/normal/host-before。新普通候选、全部独有证据、合成档与唯一回退保留；个人档、Unity、作者冻结包不动，构建与清理均已结束。回执Cold474/review.json。作者继续MAIN473双喷口GP008映射及同包绑定回退，任务没有变化，不重复派工或重包；N374-01仍随实际UI11。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    raw=path.read_text('utf-8-sig');start=raw.index('## MAIN474 ·');end=raw.index('## MAIN473 · P9备用收口',start)
    assert raw[start:end].count('\n## ')==0,'Preserve concurrently inserted author content'
    md.replace_section(path,'## MAIN474 ·','## MAIN473 · P9备用收口',text)
print('MAIN474 ordinary candidate retained; desktop 464 unchanged; GPU pending, no test left running.')

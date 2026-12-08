"""Close this review without promoting unreviewed graphics or touching author packages."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import atomic_write,crlf
from Quantum441.log import record
E=LAB/'Automation/Evidence/Quantum441'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(E/'normal-r4/plan.json');gate=read(E/'terminal-r4/gpu-gate.json')
clean=read(E/'cleanup441.json');prior=read(LAB/'Automation/Evidence/Specialization437/desktop-installation.json')
assert sha(Path(prior['executable']))==prior['executableSha256']
assert not any(Path(x['path']).exists() for x in clean['files'])
pending=dict(task='MAIN441',state='awaiting-gpu',ordinaryClientSHA256=plan['normalExecutableSHA'],
    candidate=str(LAB/'Builds/Wayfarer-Playable-441-r4/Windows'),latestGate=gate,
    latestGateFile=str(E/'terminal-r4/gpu-gate.json'),gpuVerified=False,installed=False,
    desktopVersion=437,backgroundWorkerRunning=False,
    resume=['python Tools/Quantum441R4/capture.py 1080','Inspect four same-SHA actual frames; if acceptable, capture.py 720 and inspect four frames',
            'Write directly inspected visual-observations-r4.json, then finish.py review',
            'Tools/Quantum442/install441.py; Quantum441R4/finish.py desktop',
            'Quantum441R4/editor.py; Install-RuntimeCandidate.ps1; enable accepted editor flag and VerifyPlayEntry'],
    preserve=['personal saves','Unity','frozen art','437 rollback','r4 candidate','all rejected image evidence'],
    cleanup={'files':len(clean['files']),'logicalBytesRemoved':clean['bytes'],'receipt':str(E/'cleanup441.json')})
p=E/'pending-release.json';p.write_bytes((json.dumps(pending,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
old='工程MAIN441继续普通客户端实际验收：r2的1080流程通过，量子/制动仪表正确；地表初入量子被近景地形/大气遮住，尚未视觉通过或发布。该工程项不转嫁给作者重画。桌面现仍437。存档未访问，Unity/冻结包保持。'
new='工程MAIN441：r4普通客户端已封包（c859541f…），补近距离行星背景遮挡与高速单位重叠。r1/r2/r3地表画面未获视觉通过，均未发布；r4尚无实拍。GPU两次准入未满足≤15%门槛，清理后只读采样仍32.48%，没有游戏进程，未启动测试。桌面与编辑器仍437；没有留后台等待任务。恢复入口见Quantum441/pending-release.json；已清理96个被否决客户端程序文件（逻辑2.53GiB），保留证据、r4候选与437。个人档未访问，Unity/冻结包保持。'
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    raw=p.read_bytes()
    if new.encode('utf-8') not in raw:
        assert raw.count(old.encode('utf-8'))==1
        atomic_write(p,raw.replace(old.encode('utf-8'),new.encode('utf-8')),expected=raw)
record('本轮收口：r4准入后复查GPU 32.48%、无用户游戏，仍未启动实拍；不重复失败启动。待两档真实画面通过才能发布与同步编辑器。pending-release.json记录原候选SHA及恢复命令；后台构建/客户端均已退出。按正向清单清理96个已否决程序文件、逻辑2714312439字节，保留全部唯一证据、r4及当前437。MAIN442作者审阅与三项返修、主要阶段/备用契约已交，冻结包未改。')
print('Review recorded; unverified candidate held; rejected program cleanup verified.')

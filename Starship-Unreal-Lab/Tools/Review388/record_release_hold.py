"""Close resource acceptance; keep desktop release pending while a user game runs."""
import hashlib,json,sqlite3
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior';OUT=LAB/'Automation/Evidence/Review388'
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
editor=read(OUT/'editor-installation.json');visual=read(OUT/'normal/visual-review.json');cpu=read(OUT/'cpu.json')
assert editor['verified'] and editor['version']==388 and visual['passed'] and cpu['passed']
assert read(OUT/'normal/static.json')['sourceHashes']==cpu['sourceHashes']
assert all(sha(LAB/'Plugins/WayfarerRuntime/Source'/k)==v for k,v in cpu['sourceHashes'].items())
assert all(sha(Path(x['path']))==x['sha256'] for x in visual['images']) and len(visual['images'])==64
for h in (720,1080):
    for phase,count in ((112,18),(113,14)):
        m=read(OUT/f'terminal/shipping/{h}/phase-{phase}.json')['presentationMetrics']
        assert m['passed'] and m['inputPassed'] and m['normalSessionUnchanged'] and len(m['samples'])==count
flight=read(OUT/'normal/flight720.json');assert flight['passed'] and flight['sha256']==visual['sha256'] and flight['pid'] is None
gate=read(OUT/'release-gate-final.json');assert gate['playerActivity'] and not gate['graphicalTestStarted']
desktop=read(OUT/'desktop-held.json');assert desktop['sha256'].lower()=='b5f544f9e6ab0c76f4c3a7dba4a2a8cc56b9c5f8a839a32772e761de3f361c4b'
assert sha(Path(desktop['target']))==desktop['sha256'].lower()
db=sqlite3.connect(LAB/'Automation/workflow-gpu.sqlite')
pending=db.execute('select id,lane,status from jobs where id in (134,135)').fetchall();db.close()
assert len(pending)==2 and all(x[2]=='pending' for x in pending)
pkg=ART/'artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-motion';p=read(OUT/'package.json')
assert sha(pkg/'SHA256SUMS.txt')==p['manifestSHA'] and all(sha(pkg/k)==v for k,v in p['files'].items())
cleanup_paths=[OUT/'cleanup-local-result.json',LAB/'Automation/Evidence/Cleanup-20261106-202017-795/result.json']
clean=[read(x) for x in cleanup_paths]
assert clean[0]['completed'] and clean[1]['state']=='completed'
cleanup=dict(completed=True,bytesRemoved=sum(int(x['bytesRemoved']) for x in clean),receipts=[ref(x) for x in cleanup_paths],personalSaveAccessed=False,originalsPreserved=True,currentCandidatePreserved=True,hotCaches='Reusable native/packaging caches retained under existing cache policy; only completed one-shot editor host closed.')
write(OUT/'cleanup-review.json',cleanup)
receipt=dict(task='MAIN388',resourceReview='accepted',package=ref(pkg/'SHA256SUMS.txt'),authorBlockingRepairs=[],unrealVerified=True,gpuVerified=True,gpuScope='Ordinary MAIN388 Shipping practice: both resolutions, 14 explicit synthetic timing probes and 18 scripted practice-path captures each; not manual play or full desktop release.',installed=True,installationScope='editor module only',editorVersion=388,desktopInstalled=False,desktopVersion=387,ordinaryClientSHA=visual['sha256'],editor=ref(OUT/'editor-installation.json'),screenshotIndex=ref(OUT/'originals-for-claude.json'),evidence=dict(native=ref(OUT/'cpu.json'),browser=ref(OUT/'browser/motion-checks.json'),shipping=ref(OUT/'normal/visual-review.json'),flight720=ref(OUT/'normal/flight720.json')),release=dict(status='pending user game exit and GPU gate',pendingJobs=pending,gate=ref(OUT/'release-gate-final.json'),desktop=ref(OUT/'desktop-held.json'),next='drain 134 then 135; inspect flight1080; review.py flight; publish.py install; desktop.ps1; finish.py. Use current hash complete receipts only.'),cleanup=cleanup,personalSaveAccessed=False,unityModified=False,frozenPackagesModified=False,distribution='MAIN300 archive unchanged')
write(OUT/'review.json',receipt);write(LAB/'Docs/ArtContracts/ART-UI-12-patrol-motion-main388-review.json',receipt)
prompt='''先读 ArtRequests MAIN388、《玩家界面文案必读》和《美术资源与优化清单》。
本轮 staging-p0 与 staging-motion 已通过资源及普通客户端两档演练验收，无作者阻断返修；冻结包保持不变，不重渲、不重包。编辑器已接入，桌面发布因用户游戏运行而等待，与作者资源质量无关。

主要阶段：收口 ART-UI-12 的同版连续演练交付。唯一新图源为 Starship-Unreal-Lab/Automation/Evidence/Review388/originals-for-claude.json，逐路径与 SHA 引用，不复制或改画原图。将进入演练、受击、派工、到岗授权、接手或完工、进入/错过接应区、暂停、重新演练、返回开始界面串成一份状态到原图/现有命令的映射。只补确实缺失的映射，查重复说明或错误退出路径；不要再设计布局或重做现有连续样板。motion-* 为合成时序探针，受阻探针同样标清，不当自然游玩证据。最小交付：一个增量映射和可复现问题清单；实拍无问题就写简短收口记录。

备用项：复用同一路径检查减少动态终态、暂停恢复不补播及键盘/焦点可达性，只报实际差异、原图/状态、复现步骤和最小修法，与主交付合并一次。没有差异不重做检查器或增加截图。两个任务均不新增命令、字段、键位、倒计时、进度和说明段落，不改 Unreal/Unity/存档/灯位/冻结包，不渲染长片。

停止条件：遇到缺失的实际状态或源码依据，仅列出该缺口，完成其余映射；全部一致即结束，不为保持忙碌做新样板。N374-01 继续留到下一次实际 UI-11 交付。工程余下 1080p 航行与跨进程货运发布检查无需作者等待或重出资源。
'''
(OUT/'claude-prompt.txt').write_text(prompt,'utf8')
report=f'''## MAIN388 · UI-12 演练局部动效（Codex，2026-11-06）

**资源与工程验收通过，桌面发布待游戏退出。** 两条绘制装饰已接入：状态底带180ms、当前琥珀动作160ms；独立播放器，共用减少动态开关。暂停/结果/重开/切视/尺寸变化清除，恢复不补播，快速同类重入保持当前亮度。不改变点击区、命令、键位、灯位、玩法或存档格式。编辑器模块 MAIN388 已安装且 VerifyClient 通过，保留旧模块回退。版本索引支持已验证的独立编辑器安装回执，versions --check 已核对编辑器388/桌面387/分发300，避免把待发布误报成未安装。

冻结包工作区哈希、366项作者浏览器检查及原生生命周期/绘制/旧HUD回归通过。普通Shipping `{visual['sha256']}` 两档各14张时序探针与18张演练链原图已审阅；暂停、恢复、结果、重开、快速切换、减少动态和输入检查通过。原图与SHA见 Review388/originals-for-claude.json。探针为明确合成状态，演练链是脚本驱动实际客户端，不称人工驾驶。720p正常航行定向截图已通过（加速模拟，不作为手感/帧率证据）。无作者阻断，冻结包标记未改。

用户随后启动 EscapeFromTarkov.exe；最终只读门禁确认游戏仍在，GPU约42%。1080p航行与跨进程货运尚未验，队列134/135为pending，当前没有测试常驻。桌面仍MAIN387，原目标/存档参数不变，分发ZIP仍MAIN300；不能把本轮演练通过写成发布完成。游戏退出且连续20秒GPU≤15%后复用当前候选，完成134/135、审图，再按Review388发布工具安装；不要重复封包或重跑身份未变的已通过两档演练。

本轮只修改工程动效/定向审计和Review388工具，源码待提交；初次原生探针漏走Tick、Shipping审计变量遮蔽、重开探针漏暂停，以及相邻审计阶段夹具未隔离均已修正，失败证据与尝试见 Review388/attempts.json，未改生产守卫。已清理 {cleanup['bytesRemoved']/1024**3:.2f} GiB临时产物，当前待发布程序、原图、日志、回退与可复用热缓存保留。个人存档与Unity未访问；作者冻结包只读未改。

**给Claude（更新）**：{prompt}

'''
for path in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
    text=path.read_text('utf8');a=text.index('## MAIN388');b=text.index('## MAIN387',a)
    path.write_text(text[:a]+report+text[b:],'utf8')
path=LAB/'Docs/美术资源与优化清单.md';text=path.read_text('utf8')
marker='## MAIN388 演练局部动效'
if marker in text:text=text[:text.index(marker)].rstrip()+'\n'
text+='\n'+marker+'\n\nP0和staging-motion冻结，普通Shipping两档动效与操作链已验，无作者阻断；编辑器MAIN388已接入。桌面MAIN387因用户游戏运行保留，1080p航行和货运发布检查排队。作者只按Review388同版原图收口连续状态映射；备用检查减少动态与焦点可达性，合并一次交付，不重复制作。\n'
path.write_text(text,'utf8')
print(json.dumps(dict(resourceAccepted=True,editor=388,desktop=387,pending=pending,cleanedGiB=cleanup['bytesRemoved']/1024**3),ensure_ascii=False))

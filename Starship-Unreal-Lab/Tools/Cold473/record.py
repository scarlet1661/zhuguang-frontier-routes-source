"""Keep native evidence separate from the ordinary-client release gate."""
import json,hashlib,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Cold473'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools/Workflow'))
import shared_markdown as md
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
n=E/'native/20261111-230735-232917'; storage=E/'native/20261111-231012-667348'
assert read(n/'native.json')['passed'] and read(n/'reopen.json')['passed'] and read(storage/'save-core.json')['passed']
assert read(storage/'host-restored.json')['passed'] and read(E/'native-current.json')['productionSourceUnchanged']
overlay=read(L/'Tools/Cold473/overlay.json')
src=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert all(sha(src/r['path'])==r['productionSHA256'] and sha(L/'Tools/Cold473/candidate'/r['path'])==r['candidateSHA256'] for r in overlay['files'])
core=read(n/'core-comparison.json');assert all(x['passed'] or x['failures']==x['baselineFailures'] for x in core['results'].values())
baseline=L/'Automation/Evidence/Cold470/native/20261111-213059-974288/C03-standby-result.json'
before=read(baseline);after=read(n/'C03-standby-result.json')
assert after['arrivalQuality']==100 and after['settledNet']==1830 and abs(after['quantumSeconds']-before['quantumSeconds'])<.04
gate=read(E/'gpu-gate.json');assert not gate['eligibleForSustainedGate']
pending=dict(task='MAIN473',status='native-pass-shipping-pending',heights=[720,1080],imagesPerResolution=3,
    scenario='独立C03冷链12U启明至远望，确定性主冷却故障，原速量子与常规75%导航，X/C接管、暂停和重进，交付完整品质。',
    images=['limited-conventional-auto','manual-then-auto-resumed','arrival-settlement'],
    source=ref(L/'Tools/Cold473/overlay.json'),checks=['当前源普通客户端；受损实际位移与仪表一致、恢复导航不跳位。','暂停/重进保持状态；退出量子进入当地进近、正常落泊。','两档必要画面与存储恢复通过后才允许正式安装。'],
    gate='无用户游戏、连续20秒GPU≤15%；普通权限、RenderOffScreen、无原生窗口/OS输入。',
    noAdditionalArtRequired=True,desktop='MAIN464 r3 unchanged')
write(E/'pending-captures.json',pending)
review=dict(task='MAIN473',status='native-pass-shipping-pending',installed=False,gpuVerified=False,
    authorP9=ref(L/'Docs/ArtContracts/ART-SHIP-C03-gear-material-main473-review.json'),
    authorNext=ref(L/'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main473.json'),
    evidence={k:ref(p) for k,p in dict(navigation=n/'navigation.json',voyage=n/'journey.json',native=n/'native.json',reopen=n/'reopen.json',
        core=n/'core-comparison.json',storage=storage/'save-core.json',restoration=storage/'host-restored.json',overlay=L/'Tools/Cold473/overlay.json',
        gate=E/'gpu-gate.json',cleanup=E/'cleanup.json',pending=E/'pending-captures.json').items()},
    before=ref(baseline),navigationSecondsBefore=before['navigationSeconds'],navigationSecondsAfter=after['navigationSeconds'],
    quantumSeconds=after['quantumSeconds'],peakTemperatureC=after['peakTemperatureC'],quality=after['arrivalQuality'],netCR=after['settledNet'],
    schema=22,envelope=31,legacyMotion='15 fields unchanged when routeRate=1; optional rate only for actual derating.',
    coreExistingFailures=sum(len(v['failures']) for v in core['results'].values()),coreNewFailures=0,
    failureHistory=['Initial compile: probe local Before shadowed trip balance; renamed. No runtime change.',
        'Storage commandlet stopped before historical replay because two synthetic fixtures were absent. Added exact existing fixtures, reused all passed voyage/restore/core results and reran storage only.'],
    protections=dict(personalSaveAccessed=False,unityChanged=False,productionChanged=False,frozenPackageChanged=False,desktopChanged=False),
    noTasksLeftRunning=True)
write(E/'review.json',review)
text='''## MAIN473 · P9备用收口、自动常规段限速与尾焰适配（Codex，2026-11-11）

P9 10b9936c…39文件逐项SHA与集合核对，采纳作者结论：整船308像素/0.033%变化，中景1.07%，一次尝试即停止。只作为备用留档，不原生导入、不安装、不提亮或扩磨损；作者26项报告复用，三个标记保持false。回执ART-SHIP-C03-gear-material-main473-review.json。P7/P8原生结果不重验、实拍待空闲GPU。

Tools/Cold473的20文件隔离候选完成CPU原生验收：常规离港/进近与返航路按推进上限比例同步推进位置/速度，充能/量子/退出时长不变，ETA计入限速，冷链继续按真实时间。公开控制器同路程48.72→56.88秒；实际12U冷链航次78.12→84.78秒，量子仍24.20秒，柜温最高6°C、品质100%、净收1830CR、余额1027→2857。X/C刹停再接管、零时间保持、拒写不变/重试、第二进程精确重进通过。未修卸货后仍限速，维修既有通过项不重跑。

routeRate仅非1时进入运动记录，旧15字段保持；首次提交升schema22/envelope31，旧封套逐字节归档。存储历史185状态读写通过；六组现有核心审计无新增失败，货运/运输/矿业原12项失败与Vessel459完全相同，不能称全绿。首轮编译仅验收脚本变量重名已修；存储首轮缺两个合成夹具而提前退出，补夹具后只重跑存储，航次/恢复/核心复用。完整证据Cold473/review.json；所有宿主源码/二进制恢复，正式源未动。

最新只读门禁有client-win64-shipping.exe，GPU42.562%；没有启动图形、没有发布，桌面/编辑器仍MAIN464 r3。待同源普通客户端两档限速/接管/到港代表画面，见pending-captures.json，不能把原生数值当实际游玩或显卡验收。已按Plan→核SHA→Apply删8个完全重复的临时回退文件262346442字节，保留最新完整回退、所有失败/成功报告与合成档。个人档完全未访问，Unity与冻结包不动；全部测试已结束。

已先在聊天给Claude主要任务：C03双喷口复用GP008尾焰映射（现装DrivePlumes330仍按红隼part标签定位），只尺寸/变换建议，不新纹理/粒子/船体；最多两张720p CPU图与两次尝试。备用同包核心槽/原绑定/回退；P0没有独立Engines件，喷口几何在Hull，契约已锁P0/P7 Hull源SHA。完整边界ART-SHIP-C03-plume-fit-main473.json，提示词Cold473/claude-prompt.txt。N374-01仍随实际UI11。

'''
for path in [L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md']:
    md.replace_section(path,'## MAIN473 · P9备用收口','## MAIN472 · P8舱内材质增量验收',text)
print('MAIN473 native accepted, ordinary client held. P9 archived without import.')

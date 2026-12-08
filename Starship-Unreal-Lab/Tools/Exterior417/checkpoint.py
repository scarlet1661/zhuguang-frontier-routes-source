"""Record the CPU/native completion and the exact deferred GPU continuation."""
import ast
import json
from pathlib import Path
import capture as c
import material_adapter as a

def run():
    c.configure(a.DIGEST);identity=c.inputs()
    compiled=c.read(c.OUT/'shipping/build.json')
    a.require(compiled['hostRestored'] and compiled['testOnly'] and not compiled['installed'],'Build not safely restored')
    a.require({k.removeprefix('WayfarerRuntime/'):v for k,v in compiled['productionSources'].items()}==c.sources(),'Production changed during test build')
    binary=c.OUT/'shipping'/c.EXE.name;a.require(c.sha(binary)==compiled['sha'],'Test executable changed')
    for p in Path(__file__).parent.glob('*.py'):ast.parse(p.read_text('utf-8-sig'),filename=str(p))
    installed=c.read(a.LAB/'Automation/Evidence/Exterior416/desktop-installation.json')
    a.require(c.sha(Path(installed['executable']))==installed['executableSha256'],'Desktop changed')
    for item in installed['links']:a.require(c.sha(Path(item['path']))==item['sha256'],'Shortcut changed')
    editor=c.read(a.LAB/'Automation/Evidence/Exterior416/editor-installation.json')['module']
    a.require(c.sha(Path(editor['path']))==editor['sha256'],'Editor changed')
    # Only fixed new resource directory is checked, never any user-data directory.
    a.require(not (a.LAB/'Content/Exterior417').exists(),'Unreviewed native assets installed')
    gate=c.read(c.OUT/'gpu-gate.json')
    report=dict(task='MAIN417',candidateManifestSha256=a.DIGEST,cpuPassed=True,nativeImportReopened=True,
        testBuildPassed=True,testExecutable=dict(path=str(binary),sha256=compiled['sha']),
        gameplayRetested=False,gpuVerified=False,installed=False,desktopVersion=416,editorVersion=416,
        desktopAndShortcutsUnchanged=True,editorUnchanged=True,personalSaveAccessed=False,
        gpuGate=gate,authorBlockingIssues=[],
        knownLimits=['Selected UV0 changed while old tangents stay unchanged by contract; current parent has no normal input.',
                    'CPU preview is only a modest paint consistency improvement; actual hangar lighting and overall gain remain unverified.'],
        next='Use the prepared same-hash isolated Shipping client only after no player game and continuous 20s <=15% GPU. No reimport/rebuild.',
        sources=dict(cpu=str(a.OUT/'cpu.json'),native=str(a.OUT/'native'/a.DIGEST/'native-assets.json')))
    c.write(a.OUT/'review.json',report)
    c.write(a.LAB/'Docs/ArtContracts/ART-K01-01-starboard-hull-main417-review.json',report)
    c.write(a.OUT/'pending-captures.json',dict(task='MAIN417',candidateManifestSha256=a.DIGEST,
        executable=report['testExecutable'],normalBase=416,testOnly=True,installed=False,
        frames=['oblique-before','oblique-after','rear-after'],heights=[720,1080],
        commands=[f'python -B -X utf8 Tools/Exterior417/capture.py capture --sha {a.DIGEST} --height {h}' for h in [720,1080]],
        gate='No player game, no stop request, ordinary token, 20s external GPU <=15%; no windows/OS input/network/UAC',
        publish='Only if isolated visual gain is confirmed: add four private assets and one runtime hull binding, focused ordinary release then desktop/editor. Never publish the test EXE.'))
    p=a.LAB/'Docs/ArtRequests.md';s=p.read_text('utf-8-sig');start=s.index('## MAIN417');end=s.index('## MAIN416',start)
    section='''## MAIN417 · 右舷主船壳CPU与原生通过，整船实拍等游戏退出（Codex，2026-11-09）

candidate-starboard-hull-p0 清单 b8330243…，39项加清单共40文件通过。独立FBX对照确认6979三角、几何/显式法线/切线不变；只有约定598面材质和UV0变化，19143个未选角点与UV1保持。新隔离宿主NullRHI导入及独立重开通过：五槽映射、2张1K贴图色彩空间、标量复用现装左舷MI、无新增碰撞，四个私有资产已准备。没有重复肩/罩、玩法或个人档检查。

定向测试程序已编译，宿主恢复、正式源码身份保持MAIN416。首次玩家游戏占用约95%，其退出后短暂回落约14%；启动前新检测到 yuanshen.exe，GPU约58%，门禁停止、未启动图形客户端。**无新实拍、未安装，桌面与编辑器仍MAIN416**；程序/模块和两快捷方式SHA一致，存档未访问、Unity/冻结包未改。CPU图只见轻度材质统一，不冒称实机已改善。

下轮直接用 `Automation/Evidence/Exterior417/pending-captures.json` 的同哈希程序，两档各3张；不要重导入或重编译。工程回执 `Docs/ArtContracts/ART-K01-01-starboard-hull-main417-review.json`。确认有整船收益后才正式接入、普通客户端验收和桌面/编辑器更新。

**给Claude**：本包无CPU/原生阻断，继续冻结，不重渲重包。主要阶段为顶部—尾部材质连续性只读分区，备用为同件接界/UV最小复用清单，同包交付；当前边界不批准改顶部/尾部模型。完整可执行提示词 `Automation/Evidence/Exterior417/claude-prompt.txt`。

'''
    p.write_text(s[:start]+section+s[end:],'utf-8')
    log=a.LAB.parent/'Starship-Interior/docs/并行开发.md';old=log.read_text('utf-8-sig')
    a.require('## MAIN417 ·' not in old,'Shared entry already exists')
    log.write_text(section+old,'utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['sources','gpuGate']},ensure_ascii=False,indent=2))
if __name__=='__main__':run()

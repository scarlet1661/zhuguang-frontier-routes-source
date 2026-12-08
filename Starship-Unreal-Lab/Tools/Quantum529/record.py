"""Record CPU findings and unapplied diagnostic work; no claim of game verification."""
import hashlib
import json
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
ART = LAB.parent / 'Starship-Interior'
E = LAB / 'Automation/Evidence/Quantum529'
sys.path.insert(0, str(LAB / 'Tools'))
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from Workflow import handoff, shared_markdown as md


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))


def main():
    cpu = json.loads((E / 'cpu-review.json').read_text('utf-8'))
    prepared = json.loads((E / 'diagnostic-preparation.json').read_text('utf-8'))
    assert cpu['passed'] and not prepared['applied'] and not prepared['compiled']
    package = Path(cpu['package'])
    sources = json.loads((package / 'data/sources.json').read_text('utf-8'))
    for row in sources['sources']:
        assert sha(LAB.parent / row['path']) == row['sha256'], row['path']
    exe = LAB / 'Builds/Wayfarer-Playable-273/Windows/WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
    expected = 'ac634b4169e27c936c6d465511cec6a79a00d3ac6a24803e59461793a952a00b'
    assert sha(exe) == expected
    engine = Path('C:/Program Files/Epic Games/UE_5.8')
    paths = ['Engine/Binaries/Win64/UnrealEditor-Cmd.exe', 'Engine/Build/BatchFiles/RunUAT.bat']
    environment = dict(
        engine=str(engine), present={p:(engine/p).is_file() for p in paths},
        launcherRepairAuthorized=True, lastGuiOutcome='Stopped by physical Escape before repair started',
        noNewGuiAttempt=True, repairRunningVerified=False, causeOfMissingFiles='unknown',
        pendingUserChoice='Resume Epic repair interaction, start repair manually, or defer repair')
    write(E / 'engine-repair-status.json', environment)
    receipt = LAB / 'Docs/ArtContracts/ART-FLIGHT-03-quantum-boundary-main529-review.json'
    write(receipt, dict(
        task='MAIN529', package=str(package), packageSha256sums=cpu['sha256sums'],
        status='Read-only diagnostic accepted: identity, source references and CPU reproduction passed. Runtime cause, camera candidate, native import and GPU remain unverified.',
        allowedNext='No author repair, re-render or repack. Retain candidate-p0. Engineering first obtains actual transforms/masks/depth in one native frame after UE restoration; only then defines any needed smallest asset change. C03-only 4210 cm is a framing test candidate, not installed.',
        blockingAuthorRepairs=[], evidence=dict(path=str(E/'cpu-review.json'),sha256=sha(E/'cpu-review.json')),
        findings=[
            dict(id='A', conclusion='Sheath silhouette is the strongest match under assumed world-origin transform; actual transform still required.'),
            dict(id='B/C', conclusion='Depth clipping is plausible. Source baseline BackgroundDepthCm and native shader step threshold both equal 10000000 cm; numerical boundary interaction is a hypothesis pending GPU depth.'),
            dict(id='camera', conclusion='4210 cm fits the three author hull-only directions. Preserve K01 defaults, custom zoom, FOV and collision sweep; near-berth and complete ship visibility still need ordinary-client confirmation.')],
        visualReview='Directly viewed both analytical overlays. A follows the projected blue silhouette; B/C are inside it. These are annotated Route527 baseline photos, not new game captures.',
        limitations=cpu['limits'], diagnostics=str(E/'diagnostic-preparation.json'),
        installed=False, unrealVerified=False, gpuVerified=False))
    handoff.record(package, cpu['sha256sums'], receipt=receipt)
    block='''## MAIN529 · 量子边界分析收口与原生诊断准备（Codex，2026-11-15）

上轮在Epic修复入口被物理Esc中止，未启动验证/下载，属于无实际修复进展。本轮不重新操作界面；只读确认原引擎仍缺编辑器与RunUAT。用户此前允许本次启动器修复，但Esc后的恢复操作已单独问询，未获得新答复前不接管界面。长期六阶段目标已恢复active，原MAIN528阻塞记录保留为历史；移除原因仍未知，不归责用户或作者。

Claude FLIGHT03 candidate-p0（7eb920fc…）已交且只读验收：16文件、14项来源引用一致，两段CPU投影/取景复跑JSON相同、两张标注图逐字节相同，冻结包未变。接受诊断交付，不当作硬边根因或GPU通过。斜上沿与假设世界原点的鞘轮廓较吻合；B/C深度裁切仍待实际字段。新增源码证据：背景板默认深度与原生特效裁切阈值均为100km，等值边界值得检查，但未测就不改材质。作者无需返修、重渲、重包或新资产。

Tools/Quantum529已备一帧原生采集代码和注册补丁，尚未应用工程、编译或运行：真实FX/背景变换、材质与可见性、HUD遮罩、地形状态，以及6点浮点深度。仅用独立合成档、既有普通客户端审计入口，计划1080一张；深度为同主视角附加base pass，不能冒称直接读主视图附件，缺值或像素格不一致不得通过。备用4210cm只接受为C03取景候选，尚未改相机；保持K01、FOV、自定义缩放和碰撞规则。

P26原生证据继续复用，P27原生/两件合并实拍仍等引擎恢复；不重复MAIN526配光或已有检查。桌面SHA仍ac634b41…（MAIN526），生产源/绑定均与契约一致，存档未访问、Unity和冻结包不改。本轮无新游戏实拍，分析图引用作者包原路径。回执quantum-boundary-main529-review；证据Quantum529/cpu-review.json、diagnostic-preparation.json与engine-repair-status.json。

下一步：用户交还启动器操作或手动启动修复后恢复现有UE5.8.4；先补P27原生，再合并空间验收；量子仅先诊断一帧，不在未证实的根因上新做资产。Claude主项和备用均已完成，现无依赖齐全的新制作需求，不为保持忙碌重复派工。

'''
    for path in (LAB/'Docs/ArtRequests.md', ART/'docs/并行开发.md'):
        md.insert_before(path,'## MAIN528 · P26/P27舱内封闭验收与航行边界定位',block,
                         identity='## MAIN529 · 量子边界分析收口与原生诊断准备')
    path=LAB/'Docs/美术资源与优化清单.md'
    raw=path.read_bytes(); text=raw.decode('utf-8')
    old='状态：阻塞（MAIN528，UE5.8编辑器和构建工具缺失；恢复条件见ArtRequests，六阶段范围不变）。'
    new='状态：活动（用户已恢复；MAIN529完成新增CPU分析验收，原生/发布仍受UE5.8缺失阻塞；启动器修复被Esc中断，等待交还操作，六阶段范围不变）。'
    assert text.count(old)==1
    text=text.replace(old,new,1)
    old='Claude按MAIN528继续真实量子硬边的CPU定位，备用C03外视最小构图建议，无新资产或长渲染。'
    new='Claude的MAIN528量子定位和C03取景建议已交并经MAIN529 CPU验收，无返修/重渲/重包；先由工程补原生变换、遮罩和深度，再决定必要资源改动。'
    assert text.count(old)==1
    text=text.replace(old,new,1)
    md.atomic_write(path,md.crlf(text),expected=raw)
    write(E/'closeout.json',dict(
        cpuAcceptance=True, diagnosticPrepared=True, diagnosticCompiled=False,
        nativeRun=False, newGameImages=0, desktopVersion=526, desktopSHA256=expected,
        sourceAndBindingsUnchanged=True, personalSaveAccessed=False,
        authorFrozenUnchanged=True, noGuiInput=True, engine=environment,
        sharedMarkdownCRLF=all(p.read_bytes()==md.crlf(p.read_bytes()) for p in
            (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md',path))))
    print('MAIN529 recorded; no runtime/root-cause/install claim. Desktop remains MAIN526.')


if __name__=='__main__':
    main()

"""Record the prepared MAIN422 delta and its real resource gate, without launching work."""
import datetime
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import capture
import common as c


def run():
    capture.configure(c.SHA)
    out = capture.OUT
    build_dir = out / capture.BUILD_DIR
    build = c.read(build_dir / 'build.json')
    assert build['testOnly'] and build['hostRestored'] and not build['installed']
    assert build['sha'] == c.sha(build_dir / capture.EXE.name)
    assert c.read(out / capture.INPUT_FILE) == capture.inputs()
    assert {k.removeprefix('WayfarerRuntime/'): v for k, v in build['productionSources'].items()} == capture.sources()
    static = capture.baseline()
    assert static['sourceHashes'] == build['productionSources']
    native = c.read(c.ROOT / 'native/native-assets.json')
    assert native['reopened'] and len(native['files']) == 1
    assert native['candidateManifestSha256'] == c.SHA
    safety = c.read(build_dir / 'ubt334-safety.json')
    assert safety['exitCode'] == 0 and safety['windows'] == safety['endpoints'] == 0
    assert not (build_dir / 'authorization.json').exists()
    gate = c.read(out / 'gpu-gate.json')
    assert not gate['eligibleForSustainedGate']
    assert not any((build_dir / str(h) / 'status.json').exists() for h in (720, 1080))

    desktop = c.read(c.LAB / 'Automation/Evidence/Exterior421/desktop-installation.json')
    assert c.sha(Path(desktop['executable'])) == desktop['executableSha256'] == capture.BASE_EXE_SHA
    for link in desktop['links']:
        assert c.sha(Path(link['path'])) == link['sha256']
    editor = c.read(c.LAB / 'Automation/Evidence/Exterior421/editor-installation.json')
    assert c.sha(Path(editor['module']['path'])) == editor['module']['sha256']
    assert not (c.LAB / 'Content/Exterior422').exists()

    stamp = datetime.datetime.now().astimezone().isoformat()
    command = f'python -B -X utf8 Tools/Exterior422/capture.py capture --sha {c.SHA} --height '
    pending = dict(task='MAIN422', prepared=True, candidateManifestSha256=c.SHA,
        exe=str(build_dir / capture.EXE.name), exeSha256=build['sha'], inputIdentitySha256=c.sha(out / capture.INPUT_FILE),
        states=['rear-before','rear-after'], heights=[720,1080], totalImages=4,
        commands=[command + str(h) for h in (720,1080)],
        gate='No user game; continuous 20 seconds external GPU <=15%; ordinary token and existing window/input/authorization guards',
        reuse='Existing CPU/native/build/bundle. Do not rebuild or rerun old geometry, material, freight or repair checks.',
        next='Review all four same-camera/exposure originals. Only visible benefit permits production integration and a focused ordinary release.',
        testOnly=True, personalSaveAccessed=False)
    c.write(c.ROOT / 'pending-captures.json', pending)
    prompt = '''先读 ArtRequests MAIN422 与《美术资源与优化清单》。
candidate-top-aft-p0（a7757951…）的398面增量CPU和Unreal原生导入/重开已通过，暂无作者返修。其余面、T1基线、右舷598面、几何与五槽保持；只有一个新隔离网格，未正式安装。
主任务和同包备用均已完成，请保持冻结，不重跑旧扫描、Blender、自检、mip报告或渲染，也不重出包。工程已备好同机位720p/1080p换前换后四张实拍，等玩家游戏退出与GPU空闲直接续拍。当前没有本轮原图，不能提前判断改善。
下一制作范围暂不扩展：现阶段唯一未解决的依赖是正常整船视距的实际收益。收到原图与SHA后，只针对实拍证实的可见串色、接界或新增异常另目录做最小返修；无收益则关闭本轮R1，不追加零碎调色或改尾端/模块带/T1。通过时直接使用现包接入，不需要准备新文件。
N374-01仍并入下一次实际UI交付，不单独出包。不要修改Unreal、Unity、个人存档或任何冻结包。
'''
    (c.ROOT / 'claude-prompt.txt').write_text(prompt, 'utf-8')
    review = dict(task='MAIN422', at=stamp, candidateManifestSha256=c.SHA,
        result='CPU and isolated native accepted; GPU comparison deferred before launch',
        cpu=dict(passed=True, receipt=str(c.CPU), sha256=c.sha(c.CPU), scope='398 new faces; unchanged records reused'),
        native=dict(passed=True, receipt=str(c.ROOT / 'native/native-assets.json'), sha256=c.sha(c.ROOT / 'native/native-assets.json'), isolated=True),
        build=dict(passed=True, receipt=str(build_dir / 'build.json'), sha256=build['sha'], hostRestored=True),
        gpu=dict(executed=False, approved=False, newScreenshots=0, gate=gate),
        authorBlockingIssues=[], installed=False, desktopVersion=421, editorVersion=421,
        desktopAndEditorIdentityUnchanged=True, personalSaveAccessed=False, unityChanged=False, authorFrozenPackagesChanged=False,
        earlierInterruption=dict(receipt=str(out/'shipping/authorization.json'), requesterUnattributed=True,
            visiblePromptConfirmed=False, subsequentBuildGuardUnchanged=True, subsequentBuildAuthorizationObserved=False,
            note='Successful subsequent compilation does not attribute the earlier system event.'),
        cleanup=c.read(c.ROOT/'cleanup.json'),
        pending=str(c.ROOT/'pending-captures.json'), claudePrompt=str(c.ROOT/'claude-prompt.txt'),
        backgroundTaskRunning=False)
    c.write(c.ROOT/'review.json', review)
    c.write(c.LAB/'Docs/ArtContracts/ART-K01-01-top-aft-main422-review.json', review)
    plan = c.read(c.ROOT/'review-plan.json')
    plan.update(completed=['new398delta','singleMeshNativeCreateReopen','isolatedBundle','testOnlyBuild'],
                pending=['sameCamera7201080','visibleBenefitDecision','conditionalOrdinaryRelease'],
                currentDesktop=421, review='Automation/Evidence/Exterior422/review.json')
    c.write(c.ROOT/'review-plan.json', plan)
    text = f'''## MAIN422 · 顶部后段398面已过CPU/原生，对照程序就绪（Codex，2026-11-09）

candidate-top-aft-p0（a7757951…，20文件）已冻结交齐。只检查新增398面的UV0/材质差分：除三条FBX记录外保持基底，19743个未选UV0角点及UV1不变；6979三角、五槽，无新几何、贴图、MI或碰撞。复用旧映射/材质/玩法证据，未重跑作者整套检查或Blender。一次新网格NullRHI导入/独立重开通过，15个依赖复用；T1不带入。

**实拍尚未执行**：已完成隔离封装和测试程序（{build['sha'][:12]}…），宿主恢复。首次构建观察到系统consent进程后停止，未确认请求来源或可见弹窗；普通权限入口与宿主恢复核清、静默观察后，仅续试一次成功，原门禁未放宽，首轮日志保留。启动实拍前检测到yuanshen.exe、GPU约70%，门禁返回deferred，没有启动图形客户端。本轮无新图，桌面/编辑器仍MAIN421，程序、模块和两快捷方式SHA未变，个人档完全未访问，Unity/冻结包未改。

续作直接执行 `Automation/Evidence/Exterior422/pending-captures.json` 两条命令；每档仅rear-before/rear-after，共4张，机位/曝光/状态相同。不得重新导入、编译或跑货运维修；正常视距确有收益才定向接入并按精简方案做普通客户端发布，无收益关闭R1。回执 `Docs/ArtContracts/ART-K01-01-top-aft-main422-review.json`，证据 `Exterior422/review.json`。已清120.2MiB本轮再生缓存，保留下一次直接续拍所需资源/程序和热构建缓存；本轮构建结束，无后台测试。

**给Claude**：主任务和同包备用已完成，无作者阻断，保持原包冻结，不重渲/重包。暂不追加未获实拍依据的T1/尾端/模块带微调；收到实际原图与SHA后再定最小返修或直接接入。正常视距收益是唯一待验依赖，不为等待创造重复制作。提示词 `Automation/Evidence/Exterior422/claude-prompt.txt`。N374-01仍随实际UI交付合并。工具/文档待提交，已有未提交工作保留。

'''
    for p in (c.LAB/'Docs/ArtRequests.md', c.LAB.parent/'Starship-Interior/docs/并行开发.md'):
        s=p.read_text('utf-8-sig')
        assert s.count('## MAIN422 ·') == 1
        start=s.index('## MAIN422 ·');end=s.index('## MAIN421 ·',start)
        p.write_text(s[:start]+text+s[end:], 'utf-8')
    checklist=c.LAB/'Docs/美术资源与优化清单.md'
    s=checklist.read_text('utf-8-sig')
    note='MAIN422：T2后段398面候选a7757951已完成增量CPU与隔离原生验收、对照程序已编译；原神运行，实拍在启动前暂缓。作者无返修、主任务及同包备用均收口，不扩范围/不重包。下次复用现成程序拍两档共4张，有收益再发布；当前桌面与编辑器MAIN421不变。\n\n'
    assert 'MAIN422：T2后段398面候选' not in s
    anchor='MAIN421结果与现行范围：'
    assert s.count(anchor)==1
    checklist.write_text(s.replace(anchor,note+anchor,1),'utf-8')
    print(json.dumps(dict(task='MAIN422',cpu=True,native=True,build=True,gpu=False,desktop=421,pending=str(c.ROOT/'pending-captures.json')),ensure_ascii=False))


if __name__ == '__main__':
    run()

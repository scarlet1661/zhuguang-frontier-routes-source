"""Close MAIN369 resource review and index real MAIN370 supplements, without changing author data."""
import hashlib
import importlib.util
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/Session371'
RUN = LAB/'Automation/Evidence/Session370/shipping'
PKG = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main369'
SHA = '9b91f050161a67c876a73f352d8b6269dbef3b69da5389ad6fd3de76bf41e697'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from builds import write
from handoff import record, verify


def main():
    resources = read(OUT/'resources.json')
    browser = read(OUT/'browser/r9-shots.json')
    visual = read(OUT/'visual/frames.json')
    assert resources['passed'] and browser['passed'] and browser['checks']==252 and not browser['pageErrors']
    assert len(visual['frames'])==6 and not visual['errors']
    assert all(sha(Path(f['file']))==f['sha256'] for f in visual['frames'])
    verify(PKG,SHA)
    refs=read(PKG/'data/r9.json')
    for n in ('staging-main363','staging-main364','staging-main366'):
        verify(PKG.with_name(n),refs[n]['sha256sums'])
    build=read(RUN/'build.json')
    assert build['testOnly'] and build['hostRestored'] and not build['installed']
    assert sha(RUN/'WayfarerCandidate-Win64-Shipping.exe')==build['sha']
    source=LAB/'Plugins/WayfarerRuntime/Source'
    assert all(sha(source/n)==v for n,v in build['productionSources'].items())
    spec=importlib.util.spec_from_file_location('session370_capture_read',LAB/'Tools/Session370/capture.py')
    capture=importlib.util.module_from_spec(spec); spec.loader.exec_module(capture)
    shots=[]; native_checks=0
    for height in (720,1080):
        base=RUN/str(height)
        assert capture.accepted(base,build['sha'],height)
        for phase in (104,105,106,107):
            report=base/f'phase-{phase}.json';r=read(report)
            assert all(c['pass'] for c in r['checks']);native_checks+=len(r['checks'])
            for s in r['presentationMetrics']['samples']:
                path=base/s['file'];limited=height==720 and s['file']=='takeover-console-after.png'
                shots.append(dict(path=str(path),sha256=sha(path),height=height,phase=phase,
                    phaseReport=str(report),phaseReportSha256=sha(report),state=s['state'],
                    firstScreen=s['firstScreen'],ui=s['ui'],message=s['message'],notice=s['notice'],
                    diagnostic=s['diagnostic'],completionSaveFailed=s['completionSaveFailed'],
                    visuallyReviewed=True,eligibleForFullFrameReuse=not limited,
                    visualNote='诊断台内容与操作可读，底部HUD提示/按键条裁切叠置；仅作问题证据，不替换整张玩家图，待工程复拍。' if limited else '本次定向视图可用；按相同状态和测试档复用。'))
    assert len(shots)==12 and native_checks==60
    conn=sqlite3.connect(LAB/'Automation/workflow-gpu.sqlite');conn.row_factory=sqlite3.Row
    jobs=[dict(r) for r in conn.execute('select * from jobs where id in (93,94)')];conn.close()
    assert len(jobs)==2 and all(j['status'] in ('passed','completed') for j in jobs),jobs
    remaining=[
        'c-taken-wfail 玩家本人完成旁路写盘失败，本批未拍；不能用轮机员完工拒写图替代。',
        '720p takeover-console-after 底部 HUD 裁切，待工程定位与定向复拍；不能裁去底栏、改图或缩放1080冒充720。',
        '石脊落坪卸货、BR-001结算单、整趟结算后的重进首屏，以及同一历史派人档的部分前段，仍沿原清单单列。']
    index=dict(task='MAIN371',capturedBy='MAIN370 queue 93/94',candidateSha256=build['sha'],testOnly=True,
        baseAssetsVersion=364,images=shots,newImages=12,fullFrameReusable=11,
        scope='启明港独立合成档919CR/柜1件，承接MAIN369授权工单；轮机员完成与玩家接手为两个分支，各有真实新进程读回。不是Drive364整趟2456档。',
        method='RenderOffScreen真实Shipping/Slate命令/机器人移动；固定步长推进；无OS窗口输入，不等同人工完整游玩。',
        authorMappings={'c-bypass-wfail':'worker-completion-failed（轮机员后台完成拒写）',
                        'c-taken':'takeover-console-after（1080完整可用，720待复拍）'},
        remaining=remaining)
    write(OUT/'originals-for-claude.json',index)
    write(OUT/'visual-review.json',dict(task='MAIN371',nativeImages=[dict(path=s['path'],sha256=s['sha256'],
        eligibleForFullFrameReuse=s['eligibleForFullFrameReuse'],note=s['visualNote']) for s in shots],
        prototypeFrames=visual['frames'],prototypeKind='CPU HTML; not new Shipping screenshots',
        prototypeConclusion='三个代表状态各两档：顶部失败提示、到岗/在途归属与外视首屏正常；其它已有原图按身份和先前审图复用。',
        nativeConclusion='12张均审阅；11张可按状态复用，720接手后诊断台整幅存在底栏异常，未判整体呈现通过。'))
    write(OUT/'pending-captures.json',dict(task='MAIN371',status='engineering-followup',authorRepairRequired=False,
        candidateSha256=build['sha'],items=remaining,sourcePending=str(LAB/'Automation/Evidence/Session370/pending-captures.json'),
        note='保留MAIN370历史待拍清单；队列93/94已完成，后续须新定向机位/任务，不重跑完整旧队列。'))
    receipt=dict(task='MAIN371',date='2026-11-05',package=str(PKG),packageSha256sums=SHA,
        status='MAIN369资源与CPU交互验收通过，N369-01关闭，无阻断作者返修；另补12张Shipping原图，11张可整幅复用，720接手后诊断台底栏异常留工程复拍。',
        allowedNext='保持MAIN369冻结。按Session371索引合并可用补拍，不等待其余缺图反复出包；当前维修会话主线已完成，待原图齐后一次收口。等待工程时按《美术资源与优化清单》先做OPT-01诊断台外壳/边框材质小样，一组候选三组静帧，原几何/屏幕/灯光不变，不重做整船。',
        blockingAuthorRepairs=[],closed=['N369-01'],
        resource=dict(files=21,references=100,nativeReferences=38,states=77,checks=str(OUT/'resources.json')),
        browser=dict(checks=252,passed=True,report=str(OUT/'browser/r9-shots.json'),
                     authorWritingBuildersNotRun=[241,313],independentChecksInstead=True),
        shipping=dict(queueIds=[93,94],reports=[str(RUN/str(h)/'status.json') for h in (720,1080)],
                      nativeChecks=60,processes=8,images=12,fullFrameReusable=11,testOnly=True,
                      ordinaryClientNotUpdated=True,originalIndex=str(OUT/'originals-for-claude.json'),
                      originalIndexSha256=sha(OUT/'originals-for-claude.json')),
        engineeringFollowups=remaining,artBacklog=str(LAB/'Docs/美术资源与优化清单.md'),
        protection=dict(authorPackageModified=False,ordinarySourcesModified=False,personalSaveAccessed=False,
                        unityModified=False,desktopUpdated=False,nativeWindows=0,osInput=False),
        limits=['作者冻结包三个验证标记不改；资源通过不等于整包安装或完整玩法图形验收。',
                '919CR补拍档不得拼作历史Drive364工资/结算档；重进首屏是本次完成后的启明港外视。',
                '无新玩家功能/正式资源变化，不发布测试程序；桌面普通MAIN364保持。'])
    dst=LAB/'Docs/ArtContracts/ART-UI-11-session-main371-review.json';write(dst,receipt)
    record(PKG,SHA,receipt=dst)
    text='''## MAIN371 · MAIN369通过、完工补拍完成；常驻美术清单建立（Codex，2026-11-05）

只读验收 staging-main369（9b91f050…e697）：21文件、100引用、38张原生状态映射逐条一致；77状态，禁GPU无窗口Edge252项通过，代表性失败/到岗/外视首屏6张CPU样板审阅。N369-01关闭，无阻断作者返修。未运行会写包的241/313构建器；以独立身份/状态检查替代，冻结包与依赖不改。

队列93/94已在无用户游戏、持续20秒低GPU门禁后完成。既有MAIN370测试EXE 8e353de2…90eb，8个进程/60项原生检查、720/1080共12张新原图：轮机员完工拒写/重试、玩家接手及完成诊断台、各分支实际新进程首屏。失败保留件与伤情，成功消耗一次、推进恢复至83%，钱仍919；重进精确读回终态。真实Slate命令与机器人移动、固定步长推进，RenderOffScreen，无OS窗口/输入，不冒称人工整趟游玩。

12图均已审阅，11图可按状态整幅复用；720 takeover-console-after 底部HUD裁切叠置，诊断台读数可读但整幅不通过，留工程定位/复拍，禁止作者修图掩盖。c-bypass-wfail已有原图；c-taken-wfail（玩家本人完工拒写）不在此批，不能混用。当前919CR合成档与历史Drive364的839→2456链保持分开。原图索引：Starship-Unreal-Lab/Automation/Evidence/Session371/originals-for-claude.json；新缺图清单同目录pending-captures.json，保留MAIN370旧待拍记录。

按用户新增要求建立 Docs/美术资源与优化清单.md，16项按当前收益排序，区分现有/工程待验/可做小样/待契约；机器人、双侧尾焰、柜体、货签、港区不再误派重做。Unreal与Interior AGENTS及ArtRequests顶栏均加必读入口。每轮按阻断小修→主要任务→一项可独立次要优化接续，状态仍只记本共享日志。当前次要选OPT-01：诊断台外壳与边框材质层次小样；不改网格、UV、屏幕、灯光或正式资源，至多一组候选三组同条件静帧。不启动新船/船厂精模或长片渲染。

回执：Docs/ArtContracts/ART-UI-11-session-main371-review.json；证据Automation/Evidence/Session371。304份正式源码哈希未变，个人档未访问，Unity/作者冻结包保持；普通桌面MAIN364与分发入口不改。无新玩家功能，不能发布testOnly候选。隔离运行目录已自动回收；唯一原图/回执/待用候选保留，不删共享热缓存。测试全部退出，本轮未提交。

**给Claude** 先读MAIN371、《玩家界面文案必读》、《美术资源与优化清单》和session-main371-review。MAIN369通过，保持冻结，不重复修招聘模型或重出同包。先按Session371索引合并完工拒写/重试、1080接手诊断台与实际重进首屏；720接手后底栏异常由工程处理，c-taken-wfail仍缺，均不得改图伪造。其余未拍状态保留示意，919CR与历史2456档不混。

维修会话主要结构已完成；只把本批有效原图合并收口，不再扩成新的教学轮次。等工程剩余补拍期间，立即做清单OPT-01诊断台材质小样：先定位原可编辑源和材质槽，另目录一组候选、正面/斜侧/工作距离三组同机位同曝光对比；区分涂装、深色边框和必要裸露金属，减少塑料感但不全体压黑。保持网格/UV/屏幕/灯光/碰撞，不新增解释文字、不换整船颜色。找不到准确源件就列定位缺口，转NEED-06复用既有货签做辨认对照，不猜模型。沿现有限额后台CPU制作，不做长片；候选保留未验证标记，记录清单编号、源码/冻结资源SHA与具体收益，先交资源验收，不覆盖Unreal、Unity、存档或冻结包。

'''
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        s=p.read_text('utf-8-sig');a=s.index('## MAIN371 ·');b=s.index('## MAIN370 ·',a)
        p.write_text(s[:a]+text+s[b:],'utf8')
    doc=LAB/'Docs/美术资源与优化清单.md'
    links=re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',doc.read_text('utf8'))
    assert all((doc.parent/link).resolve().exists() for link in links),[link for link in links if not (doc.parent/link).resolve().exists()]
    write(OUT/'docs-check.json',dict(passed=True,entries=16,localLinks=len(links),
        selectedSecondary='OPT-01',ruleEntrypoints=['AGENTS.md','../Starship-Interior/AGENTS.md','Docs/ArtRequests.md'],
        document=str(doc),sha256=sha(doc)))
    print(json.dumps(dict(accepted=True,packageFiles=21,browser=252,newImages=12,fullFrameReusable=11,artEntries=16),ensure_ascii=False))


if __name__=='__main__': main()

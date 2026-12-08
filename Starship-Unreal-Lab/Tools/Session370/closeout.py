"""Record resource acceptance separately from the queued, unrun GPU supplement."""
import json
import sqlite3
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from handoff import record, verify
from builds import write, digest

OUT = LAB/'Automation/Evidence/Session370'
PKG = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1/staging-main368'
SHA = '4fd100b67fda69283f1d027ae06296541565539774ff003656e13fb2af599210'
read = lambda p: json.loads(p.read_bytes())

def main():
    resources, browser = read(OUT/'resources.json'),read(OUT/'browser/r8-shots.json')
    assert resources['passed'] and browser['passed'] and browser['checks']==230 and not browser['pageErrors']
    assert len(resources['messageChecks'])==18 and all(r['passed'] for r in resources['messageChecks'])
    build=read(OUT/'shipping/build.json')
    assert build['testOnly'] and build['hostRestored'] and not build['installed']
    assert digest(OUT/'shipping/WayfarerCandidate-Win64-Shipping.exe')==build['sha']
    root=LAB/'Plugins/WayfarerRuntime/Source'
    assert all(digest(root/n)==h for n,h in build['productionSources'].items())
    assert read(OUT/'queue-routing-check.json')['passed']
    gate=read(OUT/'shipping/720/gate.json')
    assert not (OUT/'shipping/720/status.json').exists() and not (OUT/'shipping/1080/status.json').exists()
    connection=sqlite3.connect(LAB/'Automation/workflow-gpu.sqlite')
    connection.row_factory=sqlite3.Row
    jobs=[dict(r) for r in connection.execute("select * from jobs where version=370 and lane like 'repair-finish/%'")]
    connection.close()
    assert len(jobs)==2 and all(j['status']=='pending' and j['hash']==build['sha'] for j in jobs)
    shots={
        104:['worker-completion-failed','worker-completion-retried'],
        105:['worker-completed-reopen-first'],
        106:['takeover-console-after','takeover-completed-console'],
        107:['takeover-completed-reopen-first']}
    pending=dict(task='MAIN370',status='pending-gpu-idle',testOnly=True,compiled=True,runtimeVerified=False,
        candidateSha256=build['sha'],jobs=jobs,captures=shots,
        expectedImages=12,expectedProcesses=8,guard='No user games; continuous 20 seconds external GPU <=15%; no native windows or OS input',
        scope='Continue MAIN369 authorized synthetic state at haven 919CR, kit1. Worker and takeover are separate branches, not Drive364 historical settlement.',
        prerequisite=read(OUT/'audit-inputs.json'),lastGate=str(OUT/'shipping/720/gate.json'),
        authorMappings={'c-bypass-wfail':'worker-completion-failed','c-taken':'takeover-console-after'},
        stillSeparate=['player completion save failure','mine unloading and BR-001 receipt','full-settled campaign first screen','same-campaign supply and departure-wage screens'])
    write(OUT/'pending-captures.json',pending)
    previous=read(LAB/'Docs/ArtContracts/ART-UI-11-session-main369-review.json')
    receipt=dict(task='MAIN370',date='2026-11-05',package=str(PKG),packageSha256sums=SHA,
        status='MAIN368资源与CPU会话通过；无阻断作者返修。新增完工/接手Shipping脚本已编译，GPU门禁未通过，未运行。',
        allowedNext='保持MAIN368冻结。先合并N369-01真实提示落点/首屏回填，使用Session369的40张原图；然后收敛招聘→派工/撤回→授权→维修→续运结算的一份连续会话。919CR新测试链与Drive364历史2456链分开标识，不改数字、不重复出包或长渲。',
        blockingAuthorRepairs=[],closed=['N367-01','N367-02'],nonblockingFollowups=previous['nonblockingFollowups'],
        resource=dict(files=19,references=62,states=69,changedStates=len(resources['delta']),templateUnchanged=True,
                      checks=str(OUT/'resources.json')),
        checks=dict(readonlyBrowser=230,browser=str(OUT/'browser/r8-shots.json'),independentNativeMessagePairs=18,
                    unchangedNativeCpuEvidence=resources['nativeIdentities'],writingBuildersNotRun=[84,260],
                    queueRoutingMockCases=4,queueRouting=str(OUT/'queue-routing-check.json')),
        shipping=dict(newClientLaunched=False,newImages=0,candidateSha256=build['sha'],testOnly=True,compiled=True,
                      runtimeVerified=False,queue=jobs,pending=str(OUT/'pending-captures.json'),
                      reusedPriorReview=str(LAB/'Docs/ArtContracts/ART-UI-11-session-main369-review.json'),
                      previousOriginals=str(LAB/'Automation/Evidence/Session369/originals-for-claude.json'),
                      previousImages=40,reusedNotRecaptured=True,
                      gate=dict(samples=len(gate['samples']),maximum=max(x['externalBusyPercent'] for x in gate['samples']),
                                continuousLowSeconds=gate['continuousLowSeconds'],requiredSeconds=20)),
        protection=dict(authorPackageModified=False,ordinarySourcesModified=False,personalSaveAccessed=False,
                        unityModified=False,desktopUpdated=False,desktopVersion=364,nativeWindows=0,osInput=False,hostRestored=True),
        limits=['新脚本只编译通过，尚未运行；不据此宣称完工拒写、接手诊断台或新进程画面已验。',
                '包内18条文案是原生即时Message/Notice对照；玩家稳定显示仍按N369-01原图的顶部alert/toast回填。',
                '原包验证标记不改。已有合成示意仍不是新GPU实拍；本轮不触发普通客户端发布。'])
    dst=LAB/'Docs/ArtContracts/ART-UI-11-session-main370-review.json'
    write(dst,receipt)
    verify(PKG,SHA)
    record(PKG,SHA,receipt=dst)
    text='''## MAIN370 · MAIN368通过；完工与接手补拍已编译、排队（Codex，2026-11-05）

只读验收 staging-main368（4fd100b6…9210）：19文件、62张引用图身份一致；与367交互模板逐字节相同，23个状态仅已说明的标记/来源/重进字段变化。两档浏览器230项通过，18条失败文案独立逐条对照Crew368原生矩阵一致。N367-01/02继续关闭，无阻断作者返修；冻结包不改，不重复跑写包构建器。

MAIN369已有40张原图与队列91/92通过证据直接复用，不重拍、不称为本轮新增。N369-01仍是下一合并版的小回填：原生即时Message与稳定顶部警示/通知区分，依状态与SHA选图；不能把在途撤回图当到岗撤回图，不能把外视重进首屏当座舱首屏。MAIN368的“队列91/92待补”属于打包时记录，不需改冻结说明。

新增Tools/Session370/finish.inl与capture.py，只在既有隔离宿主替换测试审计，编译完成后还原宿主，304份正式源SHA不变。沿MAIN369授权终态，拟补轮机员完工拒写/原位重试、玩家接手后诊断台、完成后两次真实进程重进，720/1080共12图。候选8e353de2…90eb为testOnly，不发布。约100秒空闲门禁95个样本中多次超过15%（最高27.488%），未连续20秒达标，未启动客户端；脚本尚未运行，不能宣称原生/GPU通过。队列93/94 pending，运行入口gpu_queue.py drain --id 93 / 94，沿原持续空闲及用户游戏门禁。

回执：Docs/ArtContracts/ART-UI-11-session-main370-review.json。新增补拍清单：Automation/Evidence/Session370/pending-captures.json。原图继续用Session369/originals-for-claude.json。Ship代码/资产、个人档、Unity和桌面MAIN364未改；无OS窗口/输入/UAC，无测试常驻。只保留下一轮必需的已编译候选、证据和工具；原有编译缓存按热缓存策略保留。

**给Claude** 先读MAIN370、《玩家界面文案必读》和session-main370-review。MAIN368通过资源/CPU会话验收，保持冻结，无新阻断，不重复修招聘逻辑。小回填先并入同一新版：按Session369原图路径/SHA替换已匹配状态的提示与重进示意，区分顶部警示/通知和即时消息。随后继续主要工作：把招聘与职责→派工失败重试/撤回→到岗授权→维修→续运交付整合为一个可回看的连续会话，保留失败/取消/重进分支。新919CR实拍链与历史Drive364的839→2456结算链明确分开，未拍状态继续标示意，不改原图数字。Session370的12张补拍尚未产生，收到原图索引再按SHA替换；除此不新增美术、不长片渲染、不单独出微小修包。

'''
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        t=p.read_text('utf8');a=t.index('## MAIN370 ·');b=t.index('## MAIN369 ·',a)
        p.write_text(t[:a]+text+t[b:],'utf8')
    print(json.dumps(dict(accepted=True,files=19,browser=230,newImages=0,queued=[j['id'] for j in jobs]),ensure_ascii=False))

if __name__=='__main__':main()

"""Record a prepared isolated candidate; never promote an unrendered build."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from capture import E,L,BASE,BASE_SHA,EXE,inputs,read,sha,write
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md

def ref(p):return dict(path=str(p),sha256=sha(p))

def main():
    built=read(E/'shipping/build.json');binary=E/'shipping'/EXE.name
    assert built['testOnly'] and built['hostRestored'] and not built['installed']
    assert sha(binary)==built['sha'] and inputs()==read(E/'inputs.json')
    ordinary=Path(read(BASE)['exe']);assert sha(ordinary)==BASE_SHA
    current=read(L/'Automation/Evidence/Vessel464/desktop-installation.json')
    assert sha(Path(current['executable']))==current['executableSha256']
    gate=read(E/'gpu-gate.json')
    rendered=[]
    for height in (720,1080):
        status=E/f'shipping/{height}/status.json'
        if status.exists():rendered.append(ref(status))
    # The GPU outcome, if any, needs explicit visual review before integration.
    write(E/'review.json',dict(task='MAIN476',status='test-only-client-built-visual-review-pending',
        build=ref(E/'shipping/build.json'),inputs=ref(E/'inputs.json'),testPlan=ref(E/'test-plan.json'),
        focusedNativeReused=ref(L/'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main475-review.json'),
        workflow=ref(E/'workflow-check.json'),gate=ref(E/'gpu-gate.json'),captures=rendered,
        gpuVerified=False,installed=False,desktopVersion=current['version'],ordinary474Unchanged=True,
        personalSaveAccessed=False,unityChanged=False,authorPackagesChanged=False,
        pending=ref(E/'pending-captures.json'),noTasksLeftRunning=True,
        cleanup=dict(builderTemporaryRollbackRemoved=True,hotCompilerCacheRetained=True,
                     newCandidateRetained=True,additionalDeletionBytes=0)))
    text='''## MAIN476 · P10独立实拍客户端已准备（Codex，2026-11-12）

复用MAIN475原生24项结果，Tools/Plume476只在隔离Shipping宿主覆盖已验3源与固定机位审计，编译通过；普通MAIN474源码/EXE未变，旧宿主原样恢复。复用MAIN474 cook，无新资产、无新烘焙。实际编译因头文件依赖重编154个动作，并发限定3，正常完成；输入门禁拒绝测试基线/版本不符，当前源码与原生候选身份核对通过。不重跑货运、维修、换船、暂停或已通过720p。

准备每档三图：斜后关闭/全推力相同机位、正后全推力；真实泊位光照、现装C03几何，固定合成出力与纹理帧，不称实际飞行。机位与输入绑定于testOnly EXE，检测真实渲染相机/曝光、双尾焰和船壳材质/独立档不变。通过两档人工审图前不接入或发布。候选身份、门禁与待拍命令见Plume476/review.json、pending-captures.json。

本轮游戏仍运行，图形项目未开始。桌面/编辑器MAIN464 r3；MAIN474只剩1080p，720p完整回执继续复用；P10待两档，P7/P8待各自实拍，P9继续仅备用。作者没有新增资源工作，沿用MAIN475提示词，无阻断不重包、不重渲；N374-01仍随实际UI11。所有自有构建已结束，临时宿主回退随构建结束清除，热编译缓存与当前候选留用，无额外清理目标；个人档/Unity/冻结包不动。

'''
    assert not rendered,'Adapt log to actual new captures before recording'
    assert not gate['eligibleForSustainedGate'],'Capture is possible: do not stop at CPU readiness'
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.replace_section(p,'## MAIN476 · P10独立实拍候选准备','## MAIN475 · P10尾焰隔离通过',text)
    print('MAIN476 ready, test-only; ordinary client and desktop unchanged.')

if __name__=='__main__':main()

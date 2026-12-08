"""Close the CPU delta and retain partial MAIN474 client acceptance, without promotion."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;E=L/'Automation/Evidence/Plume475'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md,plan
from Workflow.handoff import record
def ref(p):return dict(path=str(p),sha256=sha(p))

def main():
    first=E/'native/20261111-234651-066127';last=Path(read(E/'native-current.json')['folder'])
    a=read(first/'native.json');b=read(last/'native.json');assert b['passed']
    assert [r['name'] for r in a['checks'] if not r['passed']]==['actual fleet switch to K01 succeeds']
    assert read(first/'overlay.json')==read(last/'overlay.json')==read(H/'overlay.json')
    checks={r['name'] for r in a['checks']+b['checks'] if r['passed']}
    assert len(checks)==24
    assert all(read(p/'host-restored.json')['passed'] for p in (first,last))
    assert all(read(p/(mode+'-safety.json'))['windows']==0 for p in (first,last) for mode in ('compile','native'))
    cold=L/'Automation/Evidence/Cold474';normal=cold/'normal';ordinary=read(normal/'plan.json')
    assert read(normal/'static.json')['sourceHashes']==plan.source_hashes()
    assert sha(Path(read(normal/'static.json')['exe']))==ordinary['normalExecutableSHA']
    r=read(normal/'cold720.json');assert r['passed'] and r['pid'] is None and r['sha256']==ordinary['normalExecutableSHA']
    imageRoot=cold/'terminal/shipping/720';images=[]
    for name,digest in read(imageRoot/'originals.json').items():
        p=imageRoot/name;assert sha(p)==digest;images.append(dict(**ref(p),height=720,clientSHA256=r['sha256']))
    gate=read(E/'gpu-gate.json');assert not gate['eligibleForSustainedGate']
    visual=dict(task='MAIN474',status='720-client-complete-1080-deferred',clientSHA256=r['sha256'],images=images,
        notes=['720p central navigation, takeover notice and settlement ledger inspected; no new text overlap in those elements.',
               'Cockpit side instruments extend beyond the forward view; these images are not a full cockpit-readability review.',
               'Actual C/X actions, two process reopens, write refusal/retry and cargo unloading are covered by the current ordinary client receipt; simulation is accelerated, not manual piloting.'],
        actualClient720=ref(normal/'cold720.json'),gpu1080Verified=False,releaseApproved=False,gate=ref(E/'gpu-gate.json'))
    write(cold/'partial-visual-review.json',visual)
    pending=read(cold/'pending-captures.json');pending.update(status=visual['status'],completed=[ref(normal/'cold720.json')],
        commands=['python -X utf8 -B Tools/Cold474/capture.py 1080'],reuse='720p same-SHA complete receipt and three originals; do not rerun or rebuild.',gate=ref(E/'gpu-gate.json'))
    write(cold/'pending-captures.json',pending)
    cr=read(cold/'review.json');cr.update(status=visual['status'],actualClient720Verified=True,actualClient1080Verified=False,partialVisual=ref(cold/'partial-visual-review.json'),pending=ref(cold/'pending-captures.json'))
    write(cold/'review.json',cr)
    package=read(E/'package.json');p=Path(package['package'])
    prompt='''P10 双喷口映射已通过工程CPU与原生组件检查，无作者阻断，不重包、不重渲。正式场景仍保留隐藏的红隼核心，因此问题不只是假定的“找不到核心”；工程已在隔离候选按船型重绑，雪鸮使用独立尾焰，船壳 mat_0003 不发光。此勘误记共享交接即可，不改冻结 README。

P7/P8/P10 保持冻结，P9继续只作备用。当前主要工作是工程实拍与发布；没有新资源缺口，不追加核心发光、起落架提亮或整船重做。备用绑定、回退和隐蔽区说明已交齐，也不重复制作。收到同版实拍明确的遮挡、穿插或强度问题后，只针对指定文件另开最小增量；N374-01仍随下一次实际UI-11交付。'''
    (E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
    receipt=L/'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main475-review.json'
    write(receipt,dict(task='MAIN475',packageSha256sums=package['sha256sums'],status='CPU mapping and native rendering-component adaptation accepted; isolated only, GPU pending',
        allowedNext='Engineering GPU appearance and ordinary integration after review. Author P10 closes without new resources or repack; P7/P8 pending, P9 archive only.',blockingAuthorRepairs=[],
        package=ref(E/'package.json'),native=[ref(first/'native.json'),ref(last/'native.json')],uniquePassedChecks=24,
        implementation=ref(H/'overlay.json'),cpuViews=[ref(p/'views'/n) for n in ('C03P10_rear-oblique_full-output_CPU.png','C03P10_rear_full-output_CPU.png')],
        correction='K01 tagged actors remain hidden in the actual C03 map, so legacy initialization can bind hidden K01 instead of simply finding nothing. Native evidence confirms; no author asset change required.',
        rendering=dict(newAssets=0,sharedMaterialsChanged=False,c03CoreEmission=False,shipRootFollow=True,shipSwitchVerified=True,pauseVerified=True),
        tests=dict(firstFailure='Harness used model names instead of owned ship instance IDs. Corrected only harness; all prior component assertions reused.',nativeComponentsVerified=True,gpuVerified=False,installed=False),
        protections=dict(personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,main474OrdinaryUnchanged=True)))
    record(p,package['sha256sums'],receipt=receipt)
    clean=read(E/'cleanup.json');assert clean['completed']
    write(E/'review.json',dict(task='MAIN475',status='isolated-native-accepted-gpu-deferred',receipt=ref(receipt),nativePassed=True,gpuVerified=False,installed=False,
        actualClient474=ref(cold/'partial-visual-review.json'),pending=ref(cold/'pending-captures.json'),gate=ref(E/'gpu-gate.json'),cleanup=ref(E/'cleanup.json'),
        desktopVersion=464,editorVersion=464,noTasksLeftRunning=True,personalSaveAccessed=False,claudePrompt=ref(E/'claude-prompt.txt')))
    text='''## MAIN475 · P10尾焰隔离通过，MAIN474完成720p实拍（Codex，2026-11-11）

P10 c5c52ee8…16文件与全部引用源SHA核对，双喷口/三档尺寸独立复算通过，作者17项几何证据复用。Tools/Plume475仅3个源文件隔离适配：实际C03根变换定位两尾焰，跟随停泊高度；独立MID且不碰船壳mat_0003；换船清旧组件并恢复红隼原材质。原生普通地图24项不同断言通过：三档位置/尺寸/方向/强度、零推力/单侧损伤、暂停/终端冻结和恢复、移高/转向、真实换船往返、无碰撞阴影、共享材质及表示检查不写档。首轮验收脚本误用model名而非已拥有实例ID，换船被正确拒绝；只改脚本并只重测换船，其余20项复用，旧失败保留。确认隐藏K01核心仍在C03场景，旧问题不只是“找不到核心”，更可能绑定旧船位置；作者无需改包。回执ART-SHIP-C03-plume-fit-main475-review.json。

随后游戏退出且GPU约5%，复用MAIN474普通SHA1130568b…完成720p三图与三进程验收：实际入座/C离港、故障备用保冷及75%常规段速度、X刹停/C恢复、暂停、重进续航、远望交付拒写/原位重试、货梯卸货、结算重进不重复支付，净收1830CR、余额2857。图已审，中心导航/通知/账本无新增重叠；侧仪表部分出画，不以这三图证明完整驾驶台可读。内部加速模拟和固定采样不称人工驾驶。1080p连续空闲门禁期间StarRail.exe PID79804启动，未启动第二档客户端；GPU随后29.878%。720p完整证据复用，只剩1080p，不重编MAIN474或重跑720p。原图Cold474/terminal/shipping/720，索引originals.json；partial-visual-review.json与pending-captures.json已更新。

桌面/编辑器仍MAIN464 r3，MAIN474尚不发布；P10留隔离，不混进已封包。P7/P8仍待实拍，P9备用不导入。作者P10收口，无新模型/纹理需求，绑定回退备用也已交齐；先验现包，有实拍证实问题再最小返修，不为等待造新任务，N374-01仍留实际UI11。Claude提示词Plume475/claude-prompt.txt。

所有自有测试已退出，宿主源码/二进制恢复，正式MAIN474源与EXE未变。Plan→核路径/SHA→Apply清8个同SHA重复宿主备份262346442字节（约250MiB），原件保留Cold473/native/20261111-231012-667348/host-rollback；失败证据、独立档、唯一回退、作者包/Unity/个人档均保留。cleanup首轮沙箱CIM被拒时未删除，随后普通用户环境完成，不提升Windows管理员权限。

'''
    for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.replace_section(path,'## MAIN475 · 雪鸮双喷口尾焰隔离适配','## MAIN474 · 雪鸮备用冷却普通客户端已封包',text)
    optimization=L/'Docs/美术资源与优化清单.md'
    md.insert_before(optimization,'MAIN473：P9起落架材质',
        'MAIN475：P10双喷口映射c5c52ee8已交并通过CPU/隔离原生，作者阶段关闭，无阻断不重包。工程负责真实光照/遮挡与发布；P7/P8待实拍、P9仅备用。当前没有新的作者制作缺口，先复用现包，实拍证实后另开最小改动。',identity='MAIN475：P10双喷口映射')
    from Workflow.start import refresh
    refresh();print('MAIN475 recorded; MAIN474 720p accepted, 1080p held by StarRail; desktop unchanged.')

if __name__=='__main__':main()

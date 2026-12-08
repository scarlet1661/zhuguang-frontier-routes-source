"""Record inspected MAIN505 originals and synchronize existing release records."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Supply505';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance

def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA'];images=[]
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity
    for h in (720,1080):
        p=O/f'client{h}.json';r=read(p)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        out=Path(r['output']);a=read(out/'phase-125.json');b=read(out/'phase-126.json')
        ma=a['presentationMetrics'];mb=b['presentationMetrics']
        assert a['passed'] and b['passed'] and ma['finalState']==mb['loadedState']
        assert ma['transactionRecovery'] and mb['transactionRecovery'] and ma['flightHandoff'] and mb['flightHandoff']
        assert ma['completedSupply']==2 and mb['completedSupply']==3
        bill=mb['finalState']['receipt']
        assert bill['net']==2135 and bill['completion_bonus']==450
        r.update(transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,
            campaignEvidence={str(out/f'phase-{n}.json'):sha(out/f'phase-{n}.json') for n in (125,126)})
        write(p,r)
        for n in ('supply-final-terms','supply-delivery-refused','supply-final-ledger'):
            q=out/(n+'.png');assert note['images'][str(q)]==sha(q)
            images.append(dict(height=h,state=n,path=str(q),sha256=sha(q),sourceReceipt=str(p)))
    assert len(images)==len(note['images'])==6
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions+=['/normalEntry']
        if name=='transaction-recovery':assertions+=['/transactionRecovery']
        if name=='flight-handoff':assertions+=['/flightHandoff']
        if name=='cross-process-freight':assertions+=['/crossProcessFreight']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,505))
    write(E/'originals-for-claude.json',dict(task='MAIN505',ordinaryClient=True,sha256=identity,images=images,
        simulationAccelerated=True,manualHelmTest=False,syntheticSave=True))
    print('MAIN505 normal campaign and six directly inspected originals accepted.')

def desktop():
    old=L/'Automation/Evidence/Review504/desktop-installation.json';r=read(old)
    assert read(O/'installed.json')['installed'] and sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=505,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(old),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN505; exact shortcut and save arguments preserved.')

def closeout():
    from Workflow.shared_markdown import replace_section
    build=read(E/'editor-r1/build-status.json');entry=read(L/'Automation/Evidence/play-entry-final.json')
    installed=read(L/'Automation/Evidence/runtime-candidate.json')
    module=L/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert build['exitCode']==0 and entry['passed'] and entry['sourceAssetsUnchanged'] and not entry['personalSaveAccessed'] and not entry['nativeWindow']
    assert installed['buildStatus'].replace('\\','/').endswith('Supply505/editor-r1/build-status.json')
    assert sha(module)==build['binaries']['Plugins\\WayfarerRuntime\\Binaries\\Win64\\UnrealEditor-WayfarerRuntime.dll']
    statuses=sorted((L/'Automation/Evidence').glob('VerifyPlayEntry-*-status.json'),key=lambda p:p.stat().st_mtime_ns)
    status=statuses[-1];assert read(status)['exitCode']==0
    assert status.stat().st_mtime_ns>(E/'editor-r1/build-status.json').stat().st_mtime_ns
    write(E/'editor-entry-verification.json',entry)
    write(E/'editor-installation.json',dict(task='MAIN505',version=505,installed=True,verified=True,
        module=dict(path=str(module),sha256=sha(module)),build=str(E/'editor-r1/build-status.json'),backup=installed['backup'],
        entryVerification=str(E/'editor-entry-verification.json'),entryVerificationStatus=str(status),
        validationScope='NullRHI default editor/map entry; normal Shipping campaign and six originals provide gameplay/visual evidence. No editor window or personal profile.',
        ordinaryClientSHA256=build['ordinaryClientSHA256'],personalSaveAccessed=False))
    assert read(E/'desktop-installation.json')['programUpdated'] and read(O/'acceptance-verified.json')['passed']
    author=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-17-supply-agreement-v1/staging-p0'
    assert sha(author/'SHA256SUMS.txt')=='eb746b901950d9c5fd8a2d25d172e5d3b95317ecedfc108aa7843cd4792f5444'
    review=dict(task='MAIN505',feature='Three-batch long-term supply',installed=True,unrealVerified=True,gpuVerified=True,
        authorPackageUnchanged=True,authorAdapterInstalled=False,authorReview=str(L/'Docs/ArtContracts/ART-UI-17-supply-agreement-main505-review.json'),
        route=['outer_hub','belt_mine'],unitsPerBatch=8,netUpperCR=[1685,1685,2135],lastNetIncludesBonusCR=450,
        scope='Sequential immutable contracts; progress from committed ledger, final reward in the third delivery transaction. F1 sole delivery action, F2 navigation link. No new save schema or background income.',
        evidence={str(p):sha(p) for p in [O/'acceptance-verified.json',E/'native-current.json',E/'core-baseline-comparison.json',E/'originals-for-claude.json',E/'desktop-installation.json',E/'editor-installation.json']},
        knownLegacyRegressionFailures=12,newLegacyRegressionFailures=0,
        firstCaptureFailure='Existing Disclosure uses rendered caption, not Info key; corrected fixed observer only, failed originals/receipts retained.',
        simulationAccelerated=True,manualHelmTest=False,personalSaveAccessed=False,unityChanged=False,nativeWindow=False,osInput=False)
    cleanup=[read(E/f'cleanup-{n}.json') for n in ('normal','normal-r1')]
    assert all(r['completed'] for r in cleanup)
    review['cleanup']=dict(bytesFreed=sum(r['bytes'] for r in cleanup),filesRemoved=sum(len(r['files']) for r in cleanup),scope='Same-SHA duplicate host backups only; retained exact copies and all unique rollback/evidence.')
    write(E/'review.json',review)
    block='''## MAIN505 · 三批长期供货已发布，UI17正式绑定并行（Codex，2026-11-13）

桌面和编辑器已同步MAIN505。北辰补给站→砾环采掘点，三批各8U；前两批净上限1685 CR，末批2135 CR已含450 CR履约奖励。按顺序交付，每批计入完成趟数；批间可接其它委托或交易。旧矿带补给不追认，不加存档字段、计时、自动接单或离线收入。交付/拒写重试只有F1，F2只是“查看交付 F1”。

三进程原生事务及既有合同18项通过。普通720/1080同版各两进程走第三批接单拒写/重试、真实装货与航行、途中退出重进、截击后续航、交付拒写/重试一次、真实卸货与末批结算；净收2135与其中450奖励同一条账目。六张原图已直接审阅，原图及SHA见Supply505/originals-for-claude.json。航行使用加速模拟，不冒称自然节奏手动体验。首轮最后展开结算单的验收器ID错误已修，normal/与失败原图保留；normal-r1为最终身份，仅重建该观察器，玩法没有因此改动。六组旧核心回归仍有12个历史失败，与MAIN490逐项一致；保留原始失败，不写成全绿。

UI17 P0只读验收24条/25文件、六张设计图，冻结包未动。E505-01末批改“其中履约奖励”，E505-02只保留F1交付。正式无状态绑定仍由Claude按main505契约在P1制作；工程已用现装F2布局接入真实玩法，未把作者CPU方案标记成GPU或存档通过。

给Claude（完整提示词已先发聊天）：主项按ART-UI-17-supply-agreement-main505.json与七份原生快照做source-p1/staging-p1无状态适配；原图现在可引用Supply505/originals-for-claude.json，数值与奖励不可再算。备用同包核末批结算单、历史流水和完成进度归属。最多两试、每档三图，无新模型/贴图/长片；缺字段列缺口。N374-01仍随实际UI11交付。个人档未读取或写入，Unity/作者冻结包不变，快捷方式与原存档参数保留。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(p,'## MAIN505 · 三批长期供货原生通过，UI17接口已给','## MAIN504 · 设备材质已发布，长期供货进入方案阶段',block)
    replace_section(L/'Docs/美术资源与优化清单.md','MAIN504：','MAIN498：',
        'MAIN506：三批长期供货玩法已接入桌面/编辑器505，两档六张普通实拍通过。UI17 P1已只读验收，E505两项关闭；E506-01必须补回风险和比较行。Claude按supply-agreement-main506在P2一次收口，备用只读核完成协议后其它单结算的金额归属；最多两试/每档三图，不扩玩法、模型、贴图或长片。七份原生快照与Supply505/originals-for-claude.json已给，旧包保持冻结。MAIN504设备材质不重复验收。\n\n')
    replace_section(L/'Docs/总体策划.md','**MAIN504当前状态','**MAIN492历史状态',
        '**MAIN505当前状态（2026-11-13）**：桌面和编辑器已发布三批长期供货：北辰→砾环、每批8U、按顺序结算，末批同一次写盘发450 CR履约奖励；批间可另做生意，每批计入既有完成趟数。普通两档两进程验证第三批装卸、航行、退出重进、拒写重试与一次结算；前两批及其它委托穿插由独立原生事务验证。UI17正式适配交Claude，NPC代运仍未开放。此前地区恢复/持续补给、船舶专长、冷链模块/跃迁核心制造、雪鸮建造与冷链冗余、跨星系往返及工业港服务保持已安装状态。阶段5先收口这一份协议，不扩完整公司系统。验证的加速航行不等于手动驾驶体验；旧核心回归12项既有失败保留，详见Supply505/core-baseline-comparison.json。\n\n')
    print('MAIN505 current checkpoint, editor identity and author handoff recorded.')

if __name__=='__main__':{'review':review,'desktop':desktop,'closeout':closeout}[sys.argv[1]]()

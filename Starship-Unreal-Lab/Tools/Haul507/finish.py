"""Record the bounded haul's observed release outcome and current handoff."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Haul507';O=E/'normal-r1'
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
        assert all(m['transactionRecovery'] and m['flightHandoff'] for m in (ma,mb))
        assert ma['haul']['active'] and ma['haul']['remaining']==1
        assert not mb['haul']['active'] and mb['haul']['latest']['delta']==650 and mb['haul']['latest']['profit']==500
        assert ma['loadedState']['credits']==1062 and ma['finalState']['credits']==873 and mb['finalState']['credits']==1523
        hold=mb['finalState']['economy']['hold']
        assert hold['water']['units']==1 and hold['water']['cost']==39
        r.update(transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,
            campaignEvidence={str(out/f'phase-{n}.json'):sha(out/f'phase-{n}.json') for n in (125,126)})
        write(p,r)
        for n in ('haul-dispatch-quote','haul-settlement-refused','haul-settled-ledger'):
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
    write(O/'acceptance-verified.json',acceptance.verify(O,507))
    write(E/'originals-for-claude.json',dict(task='MAIN507',ordinaryClient=True,sha256=identity,images=images,
        simulationAccelerated=True,manualHelmTest=False,syntheticSave=True,
        values=dict(initialCredits=1062,playerWaterPurchase=39,dispatchFee=150,postDispatchCredits=873,payout=650,finalCredits=1523,haulNet=500,playerWaterUnits=1)))
    print('MAIN507 ordinary voyage, restart, retry and six originals accepted.')

def desktop():
    old=L/'Automation/Evidence/Supply505/desktop-installation.json';r=read(old)
    assert read(O/'installed.json')['installed'] and sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=507,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(old),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN507; original shortcut and save arguments preserved.')

def closeout():
    from Workflow.shared_markdown import replace_section
    build=read(E/'editor-r1/build-status.json');entry=read(L/'Automation/Evidence/play-entry-final.json')
    installed=read(L/'Automation/Evidence/runtime-candidate.json')
    module=L/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert build['exitCode']==0 and entry['passed'] and entry['sourceAssetsUnchanged'] and not entry['personalSaveAccessed'] and not entry['nativeWindow']
    assert installed['buildStatus'].replace('\\','/').endswith('Haul507/editor-r1/build-status.json')
    assert sha(module)==build['binaries']['Plugins\\WayfarerRuntime\\Binaries\\Win64\\UnrealEditor-WayfarerRuntime.dll']
    statuses=sorted((L/'Automation/Evidence').glob('VerifyPlayEntry-*-status.json'),key=lambda p:p.stat().st_mtime_ns)
    status=statuses[-1];assert read(status)['exitCode']==0 and status.stat().st_mtime_ns>(E/'editor-r1/build-status.json').stat().st_mtime_ns
    write(E/'editor-entry-verification.json',entry)
    write(E/'editor-installation.json',dict(task='MAIN507',version=507,installed=True,verified=True,
        module=dict(path=str(module),sha256=sha(module)),build=str(E/'editor-r1/build-status.json'),backup=installed['backup'],
        entryVerification=str(E/'editor-entry-verification.json'),entryVerificationStatus=str(status),
        validationScope='NullRHI normal editor/map entry; ordinary Shipping provides actual voyage and UI evidence.',
        ordinaryClientSHA256=build['ordinaryClientSHA256'],personalSaveAccessed=False))
    assert read(E/'desktop-installation.json')['programUpdated'] and read(O/'acceptance-verified.json')['passed']
    evidence=[O/'acceptance-verified.json',E/'native-current.json',E/'caption-correction.json',E/'originals-for-claude.json',E/'desktop-installation.json',E/'editor-installation.json']
    review=dict(task='MAIN507',feature='Single idle-owned-ship NPC haul',installed=True,unrealVerified=True,gpuVerified=True,
        route=['haven','relay','haven'],entrustedUnits=8,dispatchFeeCR=150,payoutCR=650,netCR=500,arrivalsRequired=2,
        scope='One owned healthy idle co-located ship; two existing player arrival cycles, no offline progress, auto-renewal, physical autonomous NPC flight or player-cargo transfer.',
        saveSchema=26,envelopeVersion=35,exactLegacyArchiveVerified=True,
        evidence={str(p):sha(p) for p in evidence},
        legacyRegressionScope='MAIN505 historical 12 failures remain recorded; new haul, signed-contract and full SaveStore recovery checks passed. No claim of all legacy tests green.',
        captionCorrection='Uncommitted settlement uses 本次应收. First ordinary campaign retained; only one UI literal changed before r1.',
        simulationAccelerated=True,manualHelmTest=False,personalSaveAccessed=False,unityChanged=False,frozenAuthorPackagesChanged=False,nativeWindow=False,osInput=False)
    cleanup=[read(E/f'cleanup-{n}.json') for n in ('normal','normal-r1')]
    assert all(r['completed'] for r in cleanup)
    review['cleanup']=dict(bytesFreed=sum(r['bytes'] for r in cleanup),filesRemoved=sum(len(r['files']) for r in cleanup),scope='Verified same-SHA duplicate packaging-host backups only; unique rollback and evidence retained.')
    write(E/'review.json',review)
    contract=L/'Docs/ArtContracts/ART-UI-18-npc-haul-main507.json';r=read(contract)
    r['status']='Installed MAIN507 desktop and editor; ordinary 720p/1080p accepted'
    r['ordinaryOriginals']=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json'))
    r['copyCorrection']='Settlement quote/refusal says 本次应收; only committed receipt/history may say 实收.'
    r['sourceHashes']={n:sha(L/n) for n in r['sourceHashes']}
    write(contract,r)
    block='''## MAIN507 · 闲置第二艘船单次代运已发布（Codex，2026-11-13）

桌面与编辑器已同步MAIN507。入口：启明港F2→船坞7→船队→选择同港完好闲置船→查看代运报价。固定启明→远望→启明、委托方货物8U；派遣费150 CR，返港应收650 CR，净收入500 CR。玩家完成两次异港到站后待结算，回启明领取；最多一单，不自动续派、不离线推进、不占玩家货舱。派出的船在结算前不能驾驶，NPC只是有限委托抽象，未新增实体自动飞船、船长角色或战斗。

三进程原生事务验证拒写/重试/重进、占船保护、防重复付款、旧档首次提交的逐字节归档、账目/工单篡改拒绝，既有合同与完整SaveStore恢复通过。普通Shipping同版720/1080各两进程实际购买1U净水、派遣、往返、中途退出重进、拒写后结算；1062−39−150+650=1523，净水仍1U/成本39，代运净收500。航行加速，非手动手感测试。首轮审图发现待结算误称实收，工程仅改为“本次应收”，r1当前六张原图已直接审阅；不重跑未受影响的原生检查。旧12项历史回归失败仍记在Supply505，不改断言或称全绿。

原图与SHA：Haul507/originals-for-claude.json；八份原生面板：snapshots-for-claude.json；发布回执review.json。首次派遣迁移schema26/envelope35并保留旧档精确归档；工程验收只用合成独立档，未枚举/读取/哈希个人PlayerData。快捷方式及原存档参数不变，Unity和作者冻结包不动。仅清理有逐文件同SHA留存的重复宿主备份，当前版/505回退/唯一证据保留。

给Claude（完整提示词已先发聊天，范围不加码）：先收口MAIN506 UI17 P2，再按ART-UI-18-npc-haul-main507.json完成UI18一套连续船队代运样板，直接读八份原生快照与六张普通原图；报价和拒写用“应收”，结算后才用“实收”。备用同包核同港/完好/空闲/余额/只读与作业中原因，以及重复输入、退出重进的归属。最多两试、每档三张，不造数、不重复截图、不做新模型/贴图/长片、不扩公司系统。完成即停，待下一玩法决定。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(p,'## MAIN507 · 闲置第二艘船单次代运（','## MAIN506 ·',block)
    replace_section(L/'Docs/总体策划.md','**MAIN505当前状态','**MAIN492历史状态',
        '**MAIN507当前状态（2026-11-13）**：桌面与编辑器已开放有限NPC代运。启明港选择完好闲置第二艘船，150 CR派遣固定8U委托方货物，玩家两次异港到站后回启明结算650 CR，净收500；同期一单，不离线推进、不自动续派、不动玩家货物。普通两档两进程验证实际往返、拒写重试与中途重进，原生验证schema26/envelope35精确旧档归档及恢复。三批长期供货、此前设施恢复、制造造船、跨星系经营保持已发布。现阶段先体验单船经营与第二船收益的取舍，不扩完整公司系统。图与回执见Haul507；加速验收不等于自然手动体验，旧核心12项历史失败仍保留。\n\n')
    replace_section(L/'Docs/美术资源与优化清单.md','MAIN506：','MAIN498：',
        'MAIN507：有限NPC代运已接入桌面/编辑器，两档六张普通原图与八份原生面板已给。Claude先完成MAIN506 UI17 P2最小收口，再按npc-haul-main507完成UI18选择/报价/失败/运输/返港/领取连续阶段，备用同包核受阻原因、重复输入与重进；每档三图/两次尝试，无新模型贴图长片、不扩公司系统。待结算只写应收。UI17风险比较E506-01保持本轮既定边界，旧冻结包不动。\n\n')
    print('MAIN507 release, editor identity, planning record and author inputs synchronized.')

if __name__=='__main__':{'review':review,'desktop':desktop,'closeout':closeout}[sys.argv[1]]()

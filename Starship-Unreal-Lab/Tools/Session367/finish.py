"""Close the resource review, preserving the author package and failed probes."""
from review import LAB, ROOT, PKG, SHA, OUT, read, sha, verify, record, write


def main():
    resources = read(OUT/'resources.json')
    browser = read(OUT/'browser/r6-shots.json')
    independent = read(OUT/'independent/independent.json')
    gate = read(OUT/'gpu-gate.json')
    assert resources['passed'] and browser['passed'] and browser['checks'] == 146
    checks = independent['checks']
    failures = [c for c in checks if not c['passed']]
    assert len(checks) == 24 and len(failures) == 6
    assert {c['name'].split(':',1)[1] for c in failures} == {
        'dismiss-employment-flag', 'failed-rehire-remains-unemployed',
        'failed-rehire-reopen-unemployed'}
    assert all(c['detail']['fl'].get('hired') is True for c in failures)
    assert not gate['nativeLaunchAllowed'] and not gate['ownBrowserProcesses']
    assert len(verify(PKG,SHA)) == 33
    identity = read(PKG/'data/r6.json')
    deps = {n:len(verify(PKG.with_name(n),identity[n]['sha256sums']))+1
            for n in ('staging-main363','staging-main364')}
    assert deps == {'staging-main363':63,'staging-main364':37}
    private = LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    source_names = ['WayfarerGameplayEngineer.cpp','WayfarerEngineer.cpp',
                    'WayfarerGameplay.cpp','WayfarerGameplayStellar.cpp','WayfarerFlight.cpp',
                    'WayfarerSession.cpp','WayfarerSessionEngineer.cpp','WayfarerWorkbench298.inl']
    sources = [{'path':str(private/n),'sha256':sha(private/n)} for n in source_names]

    contract_path = LAB/'Docs/ArtContracts/ART-UI-11-crew-entry-main367.json'
    contract = {
        'task':'MAIN367','date':'2026-11-05','status':'现有代码口径确认；非新增玩法或UI安装',
        'sourceSnapshot':sources,'package':str(PKG),'packageSha256sums':SHA,
        'gapDecisions':[
            {'gap':1,'decision':'确认','rule':'雇佣保持现有一键办理，无招聘费，不增加确认/取消弹层。解约仍受停靠、工资结清、未派推进工及公共门禁限制。',
             'source':'WayfarerGameplayEngineer.cpp:4-29 / WayfarerEngineer.cpp Hire/Dismiss'},
            {'gap':2,'decision':'修改映射，区分检查点与指令事务失败',
             'rule':'不能将派工/撤回/授权的所有失败概括为航行保存暂停；见failureCases。当前提示的实际屏幕落点和可见时序须补Shipping验收，源码推导不是实拍。'},
            {'gap':3,'decision':'确认本例，禁止全局硬编码',
             'rule':'本航程已预留只在已雇时显示，读engineer.escrow。此靠港招聘段为0 CR；航行中预留可为80 CR。雇佣/解约/职责/泵芯授权切换不收费；离港crew_reserve扣80，到港crew_paid为0，不重扣。',
             'source':'WayfarerWorkbench298.inl:688-706 / WayfarerEngineer.cpp Depart/Arrive'}],
        'failureCases':[
            {'id':'crew.navigation_checkpoint','commands':'crew:hire/dismiss/assist/standby/parts/no_parts',
             'source':'WayfarerGameplayEngineer.cpp:23','copy':'保存失败，船员指令未生效。',
             'result':'船员指令未执行；是否航行暂停由检查点分支决定。',
             'retry':'原命令在门禁允许后重试，不用crew:retry代替。'},
            {'id':'crew.command_commit','commands':'crew:hire/dismiss/assist/standby/parts/no_parts',
             'source':'WayfarerGameplayEngineer.cpp:24-31 / WayfarerSession.cpp:68-78',
             'copy':'保存失败，本次操作未生效。',
             'result':'候选状态未提交：已雇/职责/授权/余额/相关流水不变。先前成功保存的航行检查点不回滚。',
             'retry':'原按钮；写盘成功后才改变就业和权限。'},
            {'id':'drive.navigation_checkpoint.local','commands':'drive_send_starboard/drive_cancel/drive_authorize',
             'source':'WayfarerGameplay.cpp:113-120 / WayfarerFlight.cpp:64-67',
             'copy':'保存失败，航行已暂停。',
             'result':'DriveCrewCommand在Session.Act前返回；局部航行设置Flight.SaveFailed/Notice。无派工专用新文案。',
             'visibility':'实际通知何时刷新、显示在哪由工程Shipping补验。'},
            {'id':'drive.navigation_checkpoint.stellar','commands':'drive_send_starboard/drive_cancel/drive_authorize',
             'source':'WayfarerGameplayStellar.cpp:16-20,31起',
             'copy':'航程保存未成功，已停在最后确认位置；按 C 重试。',
             'result':'星系航程检查点失败，指令未执行；先恢复航行保存，不能自动补派工。'},
            {'id':'drive.action_commit','commands':'drive_send_starboard/drive_cancel/drive_authorize',
             'source':'WayfarerGameplay.cpp:117-120 / WayfarerSession.cpp:68-78,228-243',
             'copy':'保存失败，本次操作未生效。',
             'result':'派工请求或预留工单不变、抢修包不扣、无成功流水；不因这类失败设置DrivePatchSaveFailed。',
             'retry':'原派工/撤回/授权按钮仍按当前条件判断，不显示drive_crew_retry替代。'},
            {'id':'worker.progress_completion','commands':'crew:retry / drive_crew_retry',
             'source':'WayfarerGameplayEngineer.cpp:22 / WayfarerGameplay.cpp:106-120',
             'copy':None,'result':'仅供对应轮机员作业的失败标记恢复；与上述玩家下令事务失败分开。',
             'retry':'crew:retry需EngineerSaveFailed；drive_crew_retry需DrivePatchSaveFailed、已派工且已到工位。'}],
        'availabilityNotes':[
            '船员命令还受公共访问、只读、装卸忙、退出保存失败门禁。EngineerSaveFailed时除dismiss/retry路径外按现装拒绝其它职责操作。',
            'assist可在未负责或job.held时用；standby需assist且非job.held；parts在未授权或budget!=120时可用；no_parts需parts。',
            '推进远程命令需未Blocked、无终端面板、座舱或外视、非只读、无退出保存失败且装卸不忙；授权另需到诊断台。',
            '派工需已雇、柜内件>0、无已派工/工单、无冷链目标且对应推进NeedsPatch；撤回只在请求存在时。',
            '冷链parts/budget=120是单次泵芯授权；推进authorize预留柜内实体件，安装写盘成功时才kit_install扣一件，0 CR。'],
        'authorImplementationBoundary':{
            'allowed':'新目录补状态/测试/映射，复用已有画面；区分源码推导与实机证据。',
            'notAllowed':'不改冻结包、游戏价格/存档/规则，不假造新重试按钮或实拍；不重做已验通过后半程。'},
        'unrealChanged':False,'gpuVerified':False}
    write(contract_path,contract)

    repairs = [
        {'id':'N367-01','severity':'nonblocking_model_consistency','files':[
            'source-main366/rr.template.html:75','data/session-states.json:t-c-crew与四种在岗状态','session.html'],
         'reproduce':'雇佣成功→解约→下一次雇佣拒写→退出重进；720/1080一致。',
         'observed':'解约已回空缺卡，但window.__state().fl.hired仍为true；拒写重雇和重进继续为true。',
         'expected':'成功解约后hired=false；重雇拒写和重进保持false；重试成功才true，雇佣只提交一次。失败解约不能清除既有雇佣。',
         'scope':'样板模型标记不一致；当前空缺文字与雇佣按钮正确，未发现由此造成金额变化，不是已证实的Shipping故障。',
         'evidence':str(OUT/'independent/independent.json'),'mergeNextDelivery':True},
        {'id':'N367-02','severity':'interface_documentation','files':['crew-entry-map.md:2,5','r6-fields.md:5'],
         'observed':'缺口2只描述航行检查点失败，未覆盖Session.Commit拒写；在岗可用条件也有摘要省略。',
         'expected':'按crew-entry-main367契约分检查点、指令提交、后台作业完成三层；不把所有失败映射为航行暂停或重试保存。完整门禁引用源码，不增加玩家解释段落。',
         'scope':'现装分支已存在，本轮确认接口，不要求新玩法；实际落点/时序待工程补拍。','mergeNextDelivery':True}]

    pending = {
        'task':'MAIN367','status':'blocked_player_and_missing_capture_hooks','owner':'Codex',
        'gateEvidence':str(OUT/'gpu-gate.json'),'gate':'无用户游戏且GPU连续20秒<=15%后才能启动；当前Endfield运行。',
        'executableQueueSubmitted':False,
        'reason':'现有固定Shipping阶段没有本轮全部新机位；这是待补拍清单，不冒称已启动后台捕获。',
        'resolutions':[720,1080],
        'referenceIndex':str(LAB/'Automation/Evidence/Drive364/main364-originals-for-claude.json'),
        'independentBranches':[
            {'resolution':720,'sourceRun':'crewdrive720-29eee700','completion':'轮机员完工','finalBalance':2456},
            {'resolution':1080,'sourceRun':'crewdrive1080-ce776977','completion':'玩家接手','finalBalance':2456}],
        'items':[
            {'id':'crew-pages','states':['空缺','已雇待命','轮机员负责','泵芯已授权','雇佣未保存'],
             'assert':'同档，招聘0CR、靠港escrow0、泵芯120不是抢修包，失败原位重试一次；补拍两种保存拒写分支。'},
            {'id':'supply','states':['派人档购买页','拒写','购买成功','F3靠港缺件'],
             'assert':'不混自修2536档；派人购件后919，一件；拒写不扣款不加件。'},
            {'id':'drive-commands','states':['派工拒写','撤回拒写','授权拒写','原位重试成功'],
             'assert':'检查点与指令提交分别注入；请求/工单/件数/钱/流水不变，成功一次。'},
            {'id':'console','states':['720接手前','接手后诊断台'],
             'assert':'720已有83%完工图不能冒充接手前；如另跑720接手分支需独立身份，不替换原完工分支。'},
            {'id':'journey','states':['离港工资预留','石脊着陆','卸货','最后归位','展开BR-001结算单'],
             'assert':'同档各自跟踪，预留-80一次、结清0，交付1617，终账2456；归位不新增账。'},
            {'id':'reopen','states':['购件后','临修后','作业中','交付拒写后','派人结算后首屏'],
             'assert':'实际退出并用同一QA档新进程读回，不以HTML重进或账本代替首屏。'}],
        'captureMethod':'先增加缺失审计机位，不复跑无这些机位的旧阶段；原样Shipping、独立测试档、RenderOffScreen、无OS输入/窗口。',
        'delivery':'新增原图路径+SHA+运行ID+状态数字；未拍保持缺项，禁止改旧原图数字。'}
    write(OUT/'pending-captures.json',pending)

    visual_names = ['hire-failed-720.png','crew-authorized-720.png','hire-failed-1080.png','crew-authorized-1080.png']
    native_names = ['c-damaged-720.png','c-resumed-1080.png']
    write(OUT/'visual-review.json',{
        'task':'MAIN367','passedWithinScope':True,
        'cpuCards':[{'path':str(OUT/'independent'/n),'sha256':sha(OUT/'independent'/n)} for n in visual_names],
        'oldShippingOriginals':[{'path':str(PKG/'player'/n),'sha256':sha(PKG/'player'/n),'version':'MAIN364'} for n in native_names],
        'findings':['四张新浏览器示意卡无文字溢出，费用/状态与当前动作分行，无新长篇规则说明。',
                    '两张复用Shipping图没有改数或误混自修/派人；来源身份正确。',
                    '示意卡不是最终船员页设计/实机排版；不能据此宣布新船员页面GPU可读性通过。'],
        'scope':'审阅4张新增CPU卡和2张复用原图；其余原图沿用MAIN364审阅加本轮SHA验证。','newGameSnapshot':False})

    prompt = '''先读 ArtRequests MAIN367、《玩家界面文案必读》、Docs/ArtContracts/ART-UI-11-session-main367-review.json 和 ART-UI-11-crew-entry-main367.json。MAIN366资源与原浏览器主流程通过，原包保持冻结，不重复重出全部画面。

先在新目录修两项小问题：N367-01，雇佣→解约后样板fl.hired仍为true；成功解约须清除，重雇拒写及重进保持未雇佣，重试成功才设true；失败解约保留原雇佣。增加720/1080连续操作断言，不能只检查空缺卡。N367-02，命令映射补全检查点/指令提交/后台完成三种失败：crew检查点失败用“保存失败，船员指令未生效。”；Session.Commit拒写用“保存失败，本次操作未生效。”；推进检查点按当地/星系航行Notice，不把所有失败写成航行暂停，也不借drive_crew_retry替代派工/撤回/授权的原位重试。实际提示落点尚待工程补拍，明确标为源码推导。

小修之后直接推进主要任务：把已有“招聘与职责→派工/撤回→到岗授权→接手或完工→续运结算”会话补齐指令未保存和恢复分支，后半程直接复用363/364/366。只新增影响玩家决定的失败/撤回/重试节点：派工失败不出现请求；撤回失败保留请求；授权失败不建工单不预留件；成功重试仅一次。键盘、鼠标、长按与双击走同一命令，切页/重进不能偷偷成功；已有本职冷链与推进两套授权继续分开。没有现装来源的行为列接口缺口，不造按钮或价格。

采用确认口径：雇佣0CR，不增加确认弹窗；每航程离港预留80、到港结清0；靠港招聘段escrow=0但字段仍读数据；泵芯120额度不等于抢修包。船坞只检测/报价预览。缺失原生图由Codex按Session367/pending-captures.json补，不等待长渲染，不改数字拼图；已验画面按SHA引用。只补必要720/1080关键帧与短会话，小修和主要分支合并一个新目录；不改Unreal、Unity、存档或冻结包，持续记录日志。'''
    receipt_path = LAB/'Docs/ArtContracts/ART-UI-11-session-main367-review.json'
    receipt = {
        'task':'MAIN367','date':'2026-11-05','authorTask':'MAIN366','authorCommit':'883544d4',
        'package':str(PKG),'packageSha256sums':SHA,'files':34,'dependencies':deps,
        'status':'资源与作者既有浏览器主流程通过；独立边界发现1处样板状态标记缺项，另补1处接口映射。合并下版小修；尚未完成新增Shipping补拍。',
        'resourcePassed':True,'authorBrowser':{'passed':146,'failed':0},
        'independent':{'checks':24,'passed':18,'failed':6,'uniqueModelIssue':1,'source':str(OUT/'independent/independent.json')},
        'crossPackageImages':48,'newNativeOriginals':14,'states':52,'branchEdges':145,
        'authorChecksNotRebuilt':[103,195],'reason':'冻结包构建器会写文件；独立资源验证和只读浏览器复跑替代，不冒称重复执行作者构建。',
        'repairs':repairs,'blockingGameOrMoneyDefectsFound':[],
        'interfaceContract':{'path':str(contract_path),'sha256':sha(contract_path)},
        'authorFlags':{'unrealVerified':False,'gpuVerified':False,'installed':False,'modified':False},
        'evidence':{k:str(OUT/v) for k,v in {'resources':'resources.json','browser':'browser/r6-shots.json',
            'independent':'independent/independent.json','visual':'visual-review.json','gpuGate':'gpu-gate.json',
            'pending':'pending-captures.json'}.items()},
        'versions':{'desktop':364,'localPlayable':364,'editorDLL':333,'distributableZip':300,'checkedThisTurn':True},
        'limitations':['原生图只是MAIN364已拍画面的身份复核，本轮无新增游戏内快照。',
            '作者HTML中的退出重进是模型操作，不等于Shipping跨进程读档。',
            '当前Endfield运行，遵守用户游戏期间暂缓GPU验收；补拍清单不等于已运行任务。',
            '720与1080原生QA分别为轮机员完工/玩家接手，不混分支；自修2536另保留。'],
        'scope':{'gameplayChanged':False,'gameBuilt':False,'gpuGameStarted':False,'osInput':False,'windowsOpened':False,
                 'personalSavesAccessed':False,'unityChanged':False,'authorPackageChanged':False},
        'allowedNext':'新目录合并N367-01/02小修与现有派工/撤回/授权拒写恢复分支；复用合格画面，原包冻结，不等待长渲染。',
        'claudePrompt':prompt}
    write(receipt_path,receipt)
    record(PKG,SHA,receipt=receipt_path)

    block = '''## MAIN367 · MAIN366资源通过，招聘模型与失败映射小修已定位（Codex，2026-11-05）

staging-main366（f174a203…218c）34文件、363/364依赖63/37文件逐条一致；48张引用、14张MAIN364原图SHA与索引一致，52状态145条边不混档。禁GPU无窗口Edge复跑146项通过。独立24项18通过，6失败均为同一标记问题的3个状态×2分辨率：成功解约后fl.hired仍true，重雇拒写及重进仍true；可见空缺卡正确、未发现金额变化。N367-01为非阻断模型一致性小修，合并下版，不重复整包。作者103/195构建未重跑，以独立核对替代避免写冻结包。N366-01诊断台分类正确保留。

三项接口已答：雇佣免费一键、不增加确认弹层；escrow按字段读取，本例离港前0，预留80到港结清0；失败分检查点与事务提交，不能全部归为航行暂停。N367-02补映射：Session.Commit拒写为“保存失败，本次操作未生效。”，与船员检查点、当地/星系航行Notice及后台完成失败分开；drive_crew_retry不是派工/撤回/授权失败的通用入口。完整门禁、来源SHA与矩阵见crew-entry-main367契约；源码推导的提示落点仍待Shipping补验，不算实机通过。

审阅4张CPU示意卡和2张复用Shipping图，无新增文字冗余或裁切阻断；最终船员页布局未据此判GPU通过。Endfield仍运行，本轮没有启动游戏补拍；新增机位与失败阶段列入Session367/pending-captures.json，未假称已提交可执行队列。现有工具还需补这些机位，不能复跑不含新机位的旧阶段充数。

本轮仅资源验收和接口回执，无游戏代码/封包变化；桌面/本机可玩MAIN364、编辑器DLL MAIN333、分发ZIP MAIN300已普通环境核对。个人档未访问，Unity与作者源/冻结包未改。浏览器结束，无OS窗口/输入/UAC；没有重复大截图或编译缓存，保留唯一小型证据与失败探针，无额外清理目标。基线883544d4，既有未提交工作保留。

回执：Docs/ArtContracts/ART-UI-11-session-main367-review.json；接口：Docs/ArtContracts/ART-UI-11-crew-entry-main367.json；证据Automation/Evidence/Session367。

**给Claude** ''' + prompt + '\n\n'
    for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
        s=p.read_text(encoding='utf-8-sig')
        start=s.index('## MAIN367 · MAIN366招聘与职责会话验收')
        end=s.index('## MAIN366',start)
        p.write_text(s[:start]+block+s[end:],encoding='utf-8')
    write(OUT/'final-check.json',{'task':'MAIN367','reviewCompleted':True,'resourcePassed':True,
        'allBehaviorPassed':False,'remainingModelIssue':'N367-01','mappingFollowup':'N367-02',
        'packageUnchanged':True,'dependenciesUnchanged':True,'newGameSnapshot':False,
        'receipt':str(receipt_path),'contract':str(contract_path),'nativeBlockedByPlayer':True,
        'cleanup':'No duplicate native renders or build cache created; retain compact unique evidence and failed probes.'})
    print({'reviewCompleted':True,'resourcePassed':True,'minorFollowups':['N367-01','N367-02'],'newShippingRender':False})


if __name__ == '__main__':
    main()

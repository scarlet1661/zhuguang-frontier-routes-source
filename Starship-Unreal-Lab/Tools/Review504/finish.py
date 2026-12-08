import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review504';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance

def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA'];images=[]
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity
    for h in (720,1080):
        r=read(O/f'client{h}.json');assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        for n in ('equipment-before','equipment-lod0','equipment-lod1','equipment-lod2'):
            q=Path(r['output'])/(n+'.png');assert note['images'][str(q)]==sha(q)
            images.append(dict(height=h,state=n,path=str(q),sha256=sha(q),sourceReceipt=str(O/f'client{h}.json')))
    assert len(images)==len(note['images'])==8
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,504))
    write(E/'originals-for-claude.json',dict(task='MAIN504',ordinaryClient=True,sha256=identity,images=images,fixedObservers=True,forcedLODs=True))
    print('MAIN504 original-versus-three-LOD images accepted; unchanged campaign reused.')

def desktop():
    old=L/'Automation/Evidence/Review502/desktop-installation.json';r=read(old)
    assert read(O/'installed.json')['installed'] and sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=504,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(old),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN504; shortcut/save parameters unchanged.')
def closeout():
    from Workflow.shared_markdown import replace_section
    build=read(E/'editor/build-status.json')
    entry=read(L/'Automation/Evidence/play-entry-final.json')
    status=L/'Automation/Evidence/VerifyPlayEntry-20261113-221113-751-status.json'
    module=L/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert build['exitCode']==0 and entry['passed'] and entry['sourceAssetsUnchanged']
    assert not entry['personalSaveAccessed'] and not entry['nativeWindow']
    assert read(status)['exitCode']==0
    assert sha(module)==build['binaries']['Plugins\\WayfarerRuntime\\Binaries\\Win64\\UnrealEditor-WayfarerRuntime.dll']
    backup=L/'Automation/Backups/main131-runtime-20261113-221113-516'
    assert backup.is_dir()
    write(E/'editor-entry-verification.json',entry)
    write(E/'editor-installation.json',dict(task='MAIN504',version=504,installed=True,verified=True,
        module=dict(path=str(module),sha256=sha(module)),build=str(E/'editor/build-status.json'),backup=str(backup),
        entryVerification=str(E/'editor-entry-verification.json'),entryVerificationStatus=str(status),
        validationScope='NullRHI default editor/map entry; MAIN504 ordinary Shipping two-resolution images provide material visual evidence. No editor window or personal save accessed.',
        ordinaryClientSHA256=build['ordinaryClientSHA256'],personalSaveAccessed=False))
    assert read(E/'desktop-installation.json')['programUpdated'] and read(O/'acceptance-verified.json')['passed']
    cleanup=read(E/'cleanup-normal.json');assert cleanup['completed']
    package=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-industrial-port-v1/candidate-equipment-material-p0'
    assert sha(package/'SHA256SUMS.txt')=='6aba4b717f934211faa1b41e50ef8d143b2313288b8a4631ad90d8bd828bc75e'
    receipt=dict(task='MAIN504',authorTask='MAIN503',accepted=True,unrealVerified=True,gpuVerified=True,installed=True,
        package=dict(path=str(package),sha256sums=sha(package/'SHA256SUMS.txt'),authorFlagsUnchanged=True),
        findings=read(E/'ordinary-visual-observations.json')['observations'],authorRework=[],
        integration=dict(assets=['/Game/Industrial495/Props/SM_W06I_Prop_PartsRack','/Game/Industrial495/Props/SM_W06I_Prop_PowerCabinet'],
            assemblyRows=['industrial_exchange/interior/p03','industrial_exchange/interior/p04'],
            scope='Two private meshes, three LODs each; asset paths only. Existing materials/textures, transforms, collision, lights, exposure and gameplay unchanged.',
            rollback=str(E/'before'),desktopVersion=504,editorVersion=504),
        evidence={n:dict(path=str(E/n),sha256=sha(E/n)) for n in ['cpu.json','native/reload.json','originals-for-claude.json','ordinary-visual-observations.json','normal/acceptance-verified.json','desktop-installation.json','editor-installation.json']},
        validationScope='Normal Shipping client at a fixed normal walking viewpoint; baseline and forced LOD0/1/2 at 720p/1080p. Automatic switching distance/motion not retested; unchanged MAIN502/499 gameplay evidence reused.',
        safety=dict(personalSaveAccessed=False,unityChanged=False,authorPackageChanged=False,osInput=False,nativeWindow=False),
        cleanup=dict(receipt=str(E/'cleanup-normal.json'),sameSHAFilesRemoved=len(cleanup['files']),bytesFreed=cleanup['bytes']),
        nextAuthorContract=str(L/'Docs/ArtContracts/ART-UI-17-supply-agreement-main504.json'))
    write(E/'review.json',receipt)
    write(L/'Docs/ArtContracts/ART-WORLD-06-equipment-main504-review.json',receipt)
    block='''## MAIN504 · 设备材质已发布，长期供货进入方案阶段（Codex，2026-11-13）

MAIN503设备材质通过，桌面和编辑器已同步MAIN504。普通客户端SHA e497978d7d01e6b03671683dedce5332e1576f049dbd87cbac5f338d1120831f；原快捷方式和存档参数不变。作者冻结31文件身份、六FBX仅UV0/切线变化已核；原生导入/重开三档几何法线、两UV、槽顺序和碰撞保持。只安装工业港p03零件架/p04配电柜两私有资产，不增加贴图或实例。

普通720/1080同机位原件与候选LOD0/1/2共八张实拍通过：60cd原灯光下深架/暖灰货物、柜门/底座/侧百叶可分，三档颜色归属统一。LOD2既有几何简化未改，本轮只验强制档位颜色，不冒称自动LOD距离/运动验收。作者事后CPU阈值未作为门槛；MAIN502大厅/MAIN499交易航行已通过部分复用，不重跑。编辑器只补同源模块及NullRHI默认入口，未弹窗口。

原图及SHA：Review504/originals-for-claude.json。回执：ART-WORLD-06-equipment-main504-review.json。MAIN503无作者返修、重渲或重包；冻结作者三个标记不改。清理本轮1959份同SHA重复备份489100233字节（约466MiB），保留可用同份、唯一回退及证据；个人档完全不访问，Unity保持，无OS键鼠输入。

给Claude（完整提示词已先发聊天）：按ART-UI-17-supply-agreement-main504.json主项复用F2委托页做三批长期供货完整交互方案，分批运输结算、末批奖励、批间可另做生意，无计时/自动接单/离线收入。未定地点/货量/金额/接口null隐藏，卡外合成，最多两试、两档各三图；备用同包结算/进度/奖励的账本归属及接口缺口。不新模型/图标/长片，未定规则先列缺口，不把方案写成已开放玩法。N374-01仍随实际UI11交付。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        replace_section(p,'## MAIN504 · 设备材质增量验收与长期供货方案','## MAIN503 · 工业港后台设备材质阶段',block)
    replace_section(L/'Docs/美术资源与优化清单.md','MAIN502：','MAIN498：',
        'MAIN504：工业港p03零件架/p04配电柜三档私有UV和绑定已接入桌面/编辑器504，60cd原灯光下两档八图通过，零新贴图/实例、无作者返修。MAIN503冻结包不重渲重包。下一完整阶段为UI17三批长期供货F2方案；备用同包结算/进度/奖励账本归属，未定字段null，最多两试、每档三图，无新模型/图标/长片。契约supply-agreement-main504。\n\n')
    replace_section(L/'Docs/总体策划.md','**MAIN502当前状态','**MAIN492历史状态',
        '**MAIN504当前状态（2026-11-13）**：桌面与编辑器已发布MAIN504；本轮只更新工业港零件架/配电柜材质，未新增玩法。寂静中继恢复和持续补给、两类船舶专长、可制造冷链模块/跃迁核心、雪鸮建造与冷链冗余均已接入；MAIN499普通两档三进程验证制造核心、工业港往返、实际步行/交易拒写重试与重进，MAIN502/504复用玩法证据并补各自美术实拍。阶段1–4的首条闭环已贯通；证据见Review499/normal/journey720.json、journey1080.json及Review502/Review504回执。航行验证使用加速模拟，不代替自然节奏手动体验。阶段5先限定一份三批长期供货方案，UI17契约已交Claude，字段/金额未定，尚未实现；NPC代运未开放，不一次启动完整公司系统。\n\n')
    print('MAIN504 editor/desktop receipt and shared handoff completed; no author rework.')

if __name__=='__main__':{'review':review,'desktop':desktop,'closeout':closeout}[sys.argv[1]]()

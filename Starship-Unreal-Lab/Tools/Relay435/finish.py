"""Record inspected current-client evidence and exact desktop/editor installation."""
import shutil, sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]; E=LAB/'Automation/Evidence/Relay435'; OUT=E/'normal-r2'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha

def visual():
    identity=read(OUT/'plan.json')['normalExecutableSHA']; images=[]
    for height in (720,1080):
        receipt=OUT/f'relay{height}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and r['sha256']==identity
        assert all(r[k] for k in ('normalEntry','transactionRecovery','flightHandoff','crossProcessFreight','persistentFacility'))
        for name in ('relay-before','relay-save-failed','relay-installing','relay-restored','relay-services'):
            p=Path(r['output'])/(name+'.png')
            images.append(dict(height=height,state=name,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    review=dict(passed=True,sha256=identity,images=images,
        method='Codex directly inspected all ten current ordinary Shipping originals at 720p and 1080p.',
        findings=['The same observer view distinguishes the damaged and restored array without a workbench covering it.',
            'The refusal leaves four parts available and provides one retry action; installing and online states remain legible at both sizes.',
            'The restored depot displays 8/24 units from the supply delivery; the same session purchases one kit and reopens in another process with seven units.',
            'Original scene collision is retained; the replacement visual has no new collision and follows region loading.'],
        limitations=['Fixed observer comparison, simulated control input and accelerated navigation; not manual piloting.',
            'The post-delivery condition notification is the expected refusal from the deliberate duplicate-delivery probe; it is not a restoration failure.',
            'The site uses current graybox materials; other damaged sections and pending author material candidates are unchanged.',
            'This release proves one persistent restoration and recurring supply service, not an entire rebuilt station or a new ship specialization.'])
    write(OUT/'visual-review.json',review)
    write(E/'originals-for-claude.json',dict(task='MAIN435',sha256=identity,images=images,ordinaryClient=True,
        authorAssetsChanged=False,personalSaveAccessed=False))

def desktop():
    prior=LAB/'Automation/Evidence/Station434/desktop-installation.json';r=read(prior);installed=OUT/'installed.json'
    assert read(installed)['installed'] and read(installed)['version']==435
    assert sha(Path(r['executable']))==read(OUT/'plan.json')['normalExecutableSHA']
    for link in r['links']:assert sha(Path(link['path']))==link['sha256'],'Preserve changed shortcut'
    r.update(version=435,executableSha256=sha(Path(r['executable'])),programReceipt=str(installed),priorReceipt=str(prior),
        programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)

def editor():
    folder=E/'editor-r1';p=read(folder/'installation-plan.json');installed=read(LAB/'Automation/Evidence/runtime-candidate.json')
    build=read(Path(p['buildStatus']))
    assert (LAB/installed['buildStatus']).resolve()==Path(p['buildStatus']).resolve()
    assert build['state']=='completed' and build['exitCode']==0
    for n,h in p['sourceHashes'].items():
        assert sha(LAB/'Plugins/WayfarerRuntime/Source'/n)==h
        assert sha(Path(build['package'])/'Plugins/WayfarerRuntime/Source'/n)==h
    for row in p['files']:assert sha(Path(row['target']))==row['sha256']
    assert sha(Path(p['config']['target']))==p['config']['afterSHA256']
    dll=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert sha(dll)==installed['dllHash'].lower()
    status=max((LAB/'Automation/Evidence').glob('VerifyPlayEntry-*-status.json'),key=lambda f:f.stat().st_mtime)
    s=read(status);assert s['state']=='completed' and s['exitCode']==0 and status.stat().st_mtime>Path(p['buildStatus']).stat().st_mtime
    proof=LAB/'Automation/Evidence/play-entry-final.json';check=read(proof)
    assert check['passed'] and not check['personalSaveAccessed'] and not check['gameplayStarted']
    assert proof.stat().st_mtime>Path(p['buildStatus']).stat().st_mtime
    shutil.copy2(proof,E/'editor-entry-verification.json')
    write(E/'editor-installation.json',dict(task='MAIN435',version=435,installed=True,verified=True,module=dict(path=str(dll),sha256=sha(dll)),
        build=p['buildStatus'],backup=installed['backup'],entryVerification=str(E/'editor-entry-verification.json'),
        entryVerificationStatus=str(status),assetsReceipt=str(folder/'assets-installed.json'),sourceHashes=p['sourceHashes'],
        validationScope='NullRHI default editor/map entry; gameplay verified in the same-source ordinary Shipping client.',personalSaveAccessed=False))

def complete():
    from Workflow import shared_markdown as md
    d=read(E/'desktop-installation.json');ed=read(E/'editor-installation.json');verified=read(OUT/'acceptance-verified.json')
    assert d['version']==ed['version']==435 and ed['verified'] and verified['passed']
    assert sha(Path(d['executable']))==d['executableSha256'] and sha(Path(ed['module']['path']))==ed['module']['sha256']
    cleared=read(E/'cleanup.json')['bytes'] + read(E/'cleanup-final.json')['bytes']
    block=f'''## MAIN435 · 寂静中继站持久恢复（Codex，2026-11-10，已发布）

地区恢复首个完整切片已落地：完成中继回收→准备自营4U工程配件（可购买或复用启明加工）→寂静提交并卸货→下一次异港到站阵列上线→北辰8U备件补给委托→运回入库→中继购买工程配件/抢修包。库存上限24U，实际运输补充，购买扣库存，不自动补满；这里只恢复一处阵列与补给，不宣称整站重建。

保存边界：首次安装才升级schema16/envelope25，并留精确旧档副本；安装拒写钱货不变，重试只提交一次，建造/库存/后续委托可跨进程恢复。材料成本计地区建设，不额外扣现金。原生加工、三次补给、存档回滚与重进证据复用；save-core通过，共享旧freight/transport/mine失败与Outer425基线相同，无新增，不称全部绿色。

普通客户端两档各三进程验证安装失败重试、实际装卸、离港接管/暂停/保存、下一港激活、8U补给交付、购一件后余7U并重进保持；每档5张同版原图逐张审阅。恢复前后同机位可见阵列修复，UI无新增遮挡或裁切。只换silent_relay/004显示件，原查询碰撞保留，新件NoCollision，005/006不动。灰材质未升级；测试为独立档模拟输入和加速航行，不冒称人工驾驶。

桌面/本机可玩版MAIN435，普通EXE {d['executableSha256']}；快捷方式、原存档参数和字节保持。编辑器同源模块 {ed['module']['sha256']}，新增1资产及RelayRestoration开关；默认Play入口NullRHI通过，实际玩法凭普通Shipping。分发ZIP未更新。

首轮编译的局部变量遮蔽已修，normal/保留日志。normal-r1的720p三进程逻辑通过，但恢复后截图被作业页遮挡，不能算画面对比通过；只修验收器切F1和通知等待，并修Python回执聚合的局部变量名，normal-r2为最终同版实拍/发布身份。编辑器首轮仍读取旧Makefile漏掉两个新CPP，失败证据保留editor/；根据UE5.8本机源码，单独备份并失效这一份编译索引，editor-r1仅补两个CPP和链接，约8秒完成，保留其它热缓存。未重复未变的原生交易测试。证据Relay435/native-current.json、normal-r2/acceptance-verified.json、originals-for-claude.json（10图及SHA）、desktop-installation.json、editor-installation.json。

已按作用范围清理同哈希重复宿主回退和旧normal-r1程序共{int(cleared)}字节（约0.96GiB），见cleanup.json与cleanup-final.json；有效434回退、热缓存、失败证据、作者源/冻结包、Unity和个人存档保持。作者candidate-p0（19807af3…）无返修，不改包内标记；工程安装状态记录在独立回执。Claude下一主要/备用任务按MAIN436，不重做本次阵列。长期的船舶专长、制造与第二星系尚未实现。

'''
    for path in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        md.replace_section(path,'## MAIN435 · 寂静中继站持久恢复','## MAIN434 · 北辰服务区通行与服务接入',block)
        old=path.read_bytes();before='MAIN435普通候选720p经营/补给/三进程恢复已通过，但恢复后原图仍被作业页遮住，已修验收器显式切F1并等待短通知消退，normal-r2增量封包中；原生业务证据复用，旧原图保留，桌面/编辑器仍434。'.encode()
        if before in old:
            md.atomic_write(path,old.replace(before,'MAIN435普通客户端两档验收完成，桌面与编辑器已更新435；旧失败证据保留，原生业务证据复用。'.encode(),1),expected=old)
        old=path.read_bytes()
        before='本条不代表MAIN435已经发布。'.encode()
        if before in old[:old.index('## MAIN435'.encode())]:
            md.atomic_write(path,old.replace(before,'本条为作者任务，发布状态见MAIN435。'.encode(),1),expected=old)
    author=LAB/'Docs/ArtContracts/ART-WORLD-06-restoration-main435-review.json';r=read(author)
    r.update(gpuVerified=True,installed=True,ordinaryClientReceipt=str(OUT/'acceptance-verified.json'),originals=str(E/'originals-for-claude.json'),
        integration=dict(asset=str(LAB/'Content/Relay435/Meshes/SM_W06_Relay_ArrayRestored.uasset'),desktopVersion=435,editorVersion=435,originalColliderRetained=True))
    write(author,r)
    write(E/'completion-audit.json',dict(task='MAIN435',regionalRestorationComplete=True,longTermGoalComplete=False,
        desktopVersion=435,editorVersion=435,newOriginals=10,ordinaryClientSHA256=d['executableSha256'],editorSHA256=ed['module']['sha256'],
        personalSaveAccessed=False,remaining=['K-01 two meaningful specializations','Manufacturing a practical module','A second star system']))

if __name__=='__main__':
    {'visual':visual,'desktop':desktop,'editor':editor,'complete':complete}[sys.argv[1]]()
    print(sys.argv[1]+' recorded')

"""Close the accepted cabin release and the P14 lighting hold without rewriting author packages."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cabin483';P=L/'Automation/Evidence/Lift484'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md

def ref(p):return dict(path=str(p),sha256=sha(p))
def replace_line(p,old,new):
    raw=p.read_bytes();a,b=md.crlf(old),md.crlf(new)
    assert raw.count(a)==1,p
    md.atomic_write(p,raw.replace(a,b,1),expected=raw)

build=read(E/'editor/build-status.json')
status=L/'Automation/Evidence/VerifyPlayEntry-20261112-140133-231-status.json'
entry=L/'Automation/Evidence/play-entry-final.json'
assert build['exitCode']==read(status)['exitCode']==0 and read(entry)['passed']
for n,h in build['binaries'].items():assert sha(L/n)==h
(E/'editor-entry-verification.json').write_bytes(entry.read_bytes())
write(E/'editor-installation.json',dict(task='MAIN483',version=483,installed=True,verified=True,
    module=ref(L/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'),
    build=str(E/'editor/build-status.json'),backup=read(L/'Automation/Evidence/runtime-candidate.json')['backup'],
    entryVerification=str(E/'editor-entry-verification.json'),entryVerificationStatus=str(status),sourceHashes=build['sourceHashes'],
    ordinaryClientSHA256=build['ordinaryClientSHA256'],personalSaveAccessed=False,
    verificationScope='Same-source module and default map loaded with NullRHI; not graphical editor Play.'))
accept=read(E/'normal/acceptance-verified.json');desktop=read(E/'desktop-installation.json')
assert accept['passed'] and desktop['version']==483
assert accept['exeSHA256']==build['ordinaryClientSHA256']==sha(Path(desktop['executable']))
assets=read(E/'asset-install.json')
assert all(sha(L/n)==h for n,h in assets['files'].items())
assert sha(Path(assets['binding']['path']))==assets['binding']['afterSHA256']
for n in read(P/'native/assets.json')['assets']:assert not (L/n).exists(),'P14 must remain isolated'
cleanups=[L/'Automation/Evidence/Cabin481/cleanup.json',L/'Automation/Evidence/Cabin482/runtime/cleanup.json',E/'cleanup-normal.json']
assert all(read(p)['completed'] for p in cleanups)
cleaned=int(sum(read(p)['bytes'] for p in cleanups))
review=dict(task='MAIN483',version=483,installed=True,decision='P8, P11, P12 including thin airlock fixture, P13 and P7-r1 accepted and installed; P14 stays isolated under MAIN484.',
    packages=['candidate-p8-interior-material','candidate-p11-cabin-lighting','candidate-p12-cabin-fixtures','candidate-p12-airlock-thin','candidate-p13-boarding-material','candidate-p7-exterior-material-r1'],
    newPrivateAssets=32,changedMeshBindings=9,lights=10,fixtures=10,
    nativeEvidence=[ref(L/'Automation/Evidence/Vessel472/native-r2/assets.json'),ref(L/'Automation/Evidence/Cabin481/native-current.json'),ref(L/'Automation/Evidence/Cabin482/runtime/native-current.json'),ref(E/'native/assets.json')],
    isolatedVisualReviews=[ref(L/'Automation/Evidence'/n/'isolated-visual-review.json') for n in ('Cabin481','Cabin482','Cabin483')],
    ordinaryAcceptance=ref(E/'normal/acceptance-verified.json'),originalsForClaude=ref(E/'originals-for-claude.json'),
    desktop=ref(E/'desktop-installation.json'),editor=ref(E/'editor-installation.json'),assetInstallation=ref(E/'asset-install.json'),
    lightingCalibration='Seven aisle/service lights intensity x4. Other three, all light centers/directions and exposure unchanged. Ten fixtures follow C03 root; emergency color/restoration reused from native evidence.',
    sourceRevisions={r['path']:sha(L/r['path']) for r in read(E/'source-integration.json')['files']},
    protected=dict(geometry=True,mechanisms=True,collision=True,sharedMaterials=True,threeCockpitScreens=True,playerSave=True,Unity=True,authorPackages=True),
    limits=['Actual ordinary client title continue and enter-interior, then fixed views; not manual walking.',
            'P13 closed-ramp isolated view is a presentation pose, not a new mechanism validation.',
            'P14 deck work area lighting hold does not reopen passed right-side service-aisle views.'],
    cleanupBytes=cleaned,cleanupReceipts=[ref(p) for p in cleanups],personalSaveAccessed=False,authorFlagsUnchanged=True)
write(E/'review.json',review)
write(L/'Docs/ArtContracts/ART-SHIP-C03-cabin-main483-review.json',review)
head='## MAIN483 · 气闸薄灯、登船材质增量验收与货梯材质派工（Codex，2026-11-12）'
end='## MAIN482 · P12灯具与P7掉漆增量验收（Codex，2026-11-12）'
block=head+f'''

已发布桌面及同源编辑器MAIN483，普通EXE {accept['exeSHA256'][:12]}…。P8舱内材质、P11十灯、P12九灯壳与气闸薄灯、P13登船材质、P7-r1低位掉漆均完成原生/隔离两档必要对照及普通客户端两档各3张实拍并直接审阅。新增32个私有资产，替换9条模型绑定；七盏通道/检修灯局部强度×4，其余三灯及所有位置/方向不变，曝光不变。三块驾驶屏共享槽保护、根随动/换船释放/应急色/无写盘检查复用，无货运或维修全流程重跑。

薄灯首机位被气闸门楣遮挡，保留失败证据；CPU射线定位后只改采样眼位，720p四张已通过坡道图复用，不重拍。普通客户端正常开始界面继续、进入船内后固定观察，9个绑定/10灯/10灯壳与零临时替换核对，独立档不变；不称人工行走。编辑器默认地图NullRHI入口通过，不称图形Play。原图与SHA：Cabin483/originals-for-claude.json；完整回执ART-SHIP-C03-cabin-main483-review.json。

桌面程序白名单更新10文件，快捷方式字节/目标/UserDir参数保持，个人档未访问。按计划清理本轮重复回退/构建备份{cleaned}字节（约{cleaned/1048576:.2f}MiB），保留同SHA副本、唯一回退、失败/实拍证据与热缓存；Unity及冻结作者包不动，独立分发仍MAIN300。P9继续不安装，P10原接入保留。

MAIN483派工P14已收到，转顶部MAIN484回执：工程导入与落地外观通过，甲板位照明不足暂不安装；不要求作者重画P14，下一项为局部工作灯布局。

'''
newhead='## MAIN484 · P14货梯材质验收与左舷作业照明（Codex，2026-11-12）'
newblock=newhead+'''

P14 77e78e48…已完成35文件身份、五件仅UV0独立核对、原生ImportNormals/两UV/槽位/材质/无碰撞/重开检查。两档各4张实际Shipping隔离对照已直接审阅；沿既有Cargo.Apply摆到落地与甲板齐平，不重跑搬运车全流程。落地时深承载面、浅包边、滑架灰明显可辨；甲板齐平时基线与候选同样近黑，未通过最终外观，不安装P14，作者包不改。

E484-01为工程照明缺口，非已确认贴图缺陷。观察点(-770,-335,-22)距最近灯654.53cm，超过600cm范围，所有十灯都在范围外；既有灯主要覆盖右舷检修通道。原图与SHA：Lift484/originals-for-claude.json；范围证据lighting-gap.json；回执ART-SHIP-C03-lift-material-main484-review.json。补局部灯后只续验甲板位两档，落地结果复用，不提曝光或改贴图掩盖。

给Claude：P14无重画/重渲/重包任务。主项按ART-SHIP-C03-loading-light-main484.json，在左舷X[-1088,-250]/Y[-430,-140]作业区给最多2盏工作灯布局，复用P12灯壳/Lens，无新网格/纹理，不动十盏既有灯、船体、机构、碰撞和屏。交安装面/变换/出光及运动净空，最多两张640定位图；备用同包三态遮挡/可见性和绑定回退表。最多两次，放不下报具体缺口即停。完整提示词Lift484/claude-prompt.txt；新任务已在聊天告知，不以保持忙碌为由重复旧资源。N374-01仍随实际UI11。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(p,head,end,block)
    md.insert_before(p,head,newblock,identity=newhead)
p=L/'README.md';old=p.read_text('utf-8-sig').splitlines()[2];assert 'MAIN480' in old
replace_line(p,old,'当前入口与版本以 [实际入口](Docs/实际入口.md) 和 [当前版本](Docs/当前版本.md) 为准。桌面和编辑器已同步 MAIN483：雪鸮舱内材质、十处灯具、气闸薄灯和登船材质已通过两档实拍，低位掉漆同步。P14货梯材质落地可辨，甲板位缺照明，暂不安装；MAIN484补局部作业灯布局。[发布回执](Docs/ArtContracts/ART-SHIP-C03-cabin-main483-review.json)。下方为历史记录。')
p=L/'Docs/总体策划.md';old=next(x for x in p.read_text('utf-8-sig').splitlines() if x.startswith('**MAIN480当前状态'))
replace_line(p,old,'**MAIN484当前状态（2026-11-12）**：桌面/编辑器MAIN483已发布雪鸮舱内材质、十处灯具、气闸薄灯、登船材质及低位掉漆；P14货梯材质CPU/原生及落地实拍通过，甲板位缺光暂缓安装，下一步只补左舷作业灯布局。P9备用，双尾焰、备用冷却保货与故障限速保留，已通过玩法不重测。固定船型制造已有可玩入口，跨星系经营仍未完成。下列为历史快照。')
md.replace_section(L/'Docs/美术资源与优化清单.md','MAIN480：P7外观材质','MAIN473：P9',
    'MAIN484：桌面/编辑器已同步MAIN483（P8/P11/P12含薄灯/P13/P7-r1）。P14货梯材质仅隔离，落地收益通过、甲板位缺光待补，不重画贴图。作者主要任务为左舷装卸区最多2盏工作灯布局，复用P12，无新网格/纹理；备用同包三态遮挡/绑定回退，边界见loading-light-main484契约。最多两次/两张640定位图，缺空间报缺口，不改船体。P9继续备用，N374-01随实际UI11。\n\n')
print(dict(desktop=483,editor=483,P14='held: work-area lighting',cleanupBytes=cleaned))

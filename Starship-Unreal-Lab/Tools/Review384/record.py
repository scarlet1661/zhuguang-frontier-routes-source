"""Retain CPU evidence and immutable author identity; report a held release honestly."""
import hashlib,json,re,shutil,sqlite3,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
ART=LAB.parent/'Starship-Interior'
OUT=LAB/'Automation/Evidence/Review384'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
package=ART/'artifacts/gameplay-art/ART-OPT-01-cargo-surfaces-v1/candidate-p0'
manifest=package/'SHA256SUMS.txt'
assert sha(manifest)=='d5790f6ccf79a9ac9a157de62cf89f38c9bc7805ee6da994ef7ed455f252efca'
count=0
for line in manifest.read_text('utf-8-sig').splitlines():
    if not line.strip():continue
    match=re.fullmatch(r'([\da-fA-F]{64})\s+\*?(.+)',line);assert match,line
    p=(package/match[2]).resolve();assert p.is_relative_to(package.resolve()) and sha(p)==match[1].lower()
    count+=1
write(OUT/'frozen-final.json',dict(passed=True,package=str(package),manifestSHA=sha(manifest),verifiedEntries=count))
cpu=read(OUT/'cpu.json');assert cpu['passed']
normal=read(OUT/'normal/plan.json');assert normal['version']==384 and normal['hostRestored'] and not normal['testOnly']
static=read(OUT/'normal/static.json');assert static['sourceHashes']==cpu['sourceHashes'] and sha(Path(static['exe']))==normal['normalExecutableSHA']
desktop=read(LAB/'Automation/Evidence/Review382/desktop-installation.json')
assert sha(Path(desktop['executable']))==desktop['executableSha256']
assert not (OUT/'normal/installed.json').exists()
gate=read(OUT/'gpu-gate.json');assert gate['players'] or not gate['eligibleForSustainedGate']
with sqlite3.connect(LAB/'Automation/workflow-gpu.sqlite') as db:
    db.row_factory=sqlite3.Row
    jobs=[dict(x) for x in db.execute('select * from jobs where version=384 order by id')]
assert len(jobs)==5 and all(x['hash']==normal['normalExecutableSHA'] for x in jobs)
receipt=dict(task='MAIN384',productionSourceIntegrated=True,cpuVerified=True,ordinaryClientBuilt=True,
    ordinaryClientSHA=normal['normalExecutableSHA'],gpuVerified=False,desktopInstalled=False,desktopVersion=382,
    editorBinaryVersion=382,scope='Only six secured supplies_S1 straps; inherited textures and scalar parameters except Tint/Broad.',
    native=cpu['verification'],packageUnchanged=True,personalSaveAccessed=False,unityModified=False,
    firstAttempt=dict(path=str(OUT/'native-client/151327-884186/native.json'),
        reason='Test fixture used trade_S1 goods instead of supplies_S1 contract cargo; corrected the synthetic contract fixture, not material scope.'),
    firstBuild=dict(path=str(OUT/'normal/cook-152717.log'),
        reason='Audit include shadowed Loaded/Name in the normal-client caller (C4456). Renamed to StrapSession/StrapMeshName and reran native verification before rebuilding.'),
    queue=jobs,blocker=gate,waiting='No game process + 20 seconds GPU <=15%; same-hash Shipping images, freight and flight required before installing.',
    authorContract='Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json')
write(OUT/'review.json',receipt)
write(LAB/'Docs/ArtContracts/ART-OPT-01-cargo-straps-main384-integration-review.json',receipt)
prompt='''先读 MAIN384 和《玩家界面文案必读》，继续 Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json。当前无作者阻断返修：绑带已完成正式源码接入和CPU生命周期验证，普通客户端等GPU空闲复拍，不重做模型、纹理或冻结包。主要任务继续完成推进舱抢修演练的紧凑HUD：突出当前状态、左右推进和航速，避免遮住接应灯；重复说明移除，重试/其它演练/返回移到暂停或结果页。交720p/1080p可点样板、6–8组关键状态、Slate参数和现有命令映射。独立备用是同演练暂停、接应成功/错过的结果页，与主任务合并一次交付。不新增玩法、奖励或键位，不挪灯，不做长片；缺字段先列出再做备用。N374-01只随下一次实际UI-11合并。'''
(OUT/'claude-prompt.txt').write_text(prompt+'\n','utf-8')
text=f'''**MAIN384 阶段回执**：六段绑带正式源码已接入，单个共享私有MID覆盖固定委托箱及搬运载体；无新贴图、资产或存档字段。CPU原生通过松开/固定、完整8箱装卸、一次MID复用与GC、清空回收及共享材质不变，原会话不变；现有HUD/仪表/浮标稳定性与独立交易回归通过。首轮夹具误用trade_S1自营货箱导致数量断言失败，保留失败证据；改用supplies_S1普通委托复测通过，未扩大材质范围。

普通MAIN384 Shipping已封包（SHA `{normal['normalExecutableSHA']}`），未安装。首轮封包发现验收include中的Loaded/Name遮蔽外层同名变量（C4456），已定向改名并重新完成原生复测与封包，失败日志保留。endfield.exe运行，未启动GPU；队列{', '.join(str(x['id']) for x in jobs)}等待两档F12/航行及跨进程货运。桌面和编辑器已装模块仍MAIN382，分发仍MAIN300；本轮没有新实拍，不用MAIN383隔离图冒充。通过同源普通客户端验收后再装普通编辑器模块、更新桌面并核对原存档参数。冻结candidate-p0逐项复核不变。自有测试均已结束，未触碰个人档/Unity。Tools/Review384保存续作入口；当前编译缓存留作发布复验，不清热缓存以免重建。

'''
for path in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
    t=path.read_text('utf-8-sig');start=t.index('## MAIN384');end=t.index('## MAIN383',start)
    assert '**MAIN384 阶段回执**' not in t[start:end]
    at=t.index('**给Claude**',start,end);path.write_text(t[:at]+text+t[at:],'utf-8')
path=LAB/'Docs/美术资源与优化清单.md';t=path.read_text('utf-8-sig')
t=t.replace('货箱主项停止；绑带隔离通过、未安装','货箱主项停止；绑带MAIN384源码/CPU通过，普通客户端待GPU发布')
path.write_text(t,'utf-8')
print(json.dumps(dict(sourceIntegrated=True,cpuVerified=True,desktop=382,queued=[x['id'] for x in jobs]),ensure_ascii=False))

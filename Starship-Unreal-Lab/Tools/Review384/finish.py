"""Close MAIN384 only after same-build ordinary-client and editor installation checks."""
import hashlib,json,re,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
ART=LAB.parent/'Starship-Interior'
OUT=LAB/'Automation/Evidence/Review384'
def read(p):
    b=p.read_bytes()
    return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def record(p):return dict(path=str(p),sha256=sha(p))

installed=read(OUT/'normal/installed.json');desktop=read(OUT/'desktop-installation.json')
digest=desktop['executableSha256']
assert installed['installed'] and installed['version']==384 and desktop['version']==384
assert sha(Path(desktop['executable']))==digest and not desktop['personalSaveAccessed']
cpu=read(OUT/'cpu.json');assert cpu['passed']
assert read(OUT/'normal/static.json')['sourceHashes']==cpu['sourceHashes']
for mode in ('flow','flight720','flight1080'):
    r=read(OUT/f'normal/{mode}.json')
    assert r['passed'] and r['pid'] is None and r['sha256']==digest
for name in ('visual-review','flight-visual-review'):
    r=read(OUT/f'normal/{name}.json')
    assert r['passed'] and r['sha256']==digest and r['images']
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
for h in (720,1080):
    p=OUT/f'terminal/shipping/{h}/phase-110.json'
    r=read(p);assert r['passed'] and r['presentationMetrics']['normalSessionUnchanged']

package=ART/'artifacts/gameplay-art/ART-OPT-01-cargo-surfaces-v1/candidate-p0'
manifest=package/'SHA256SUMS.txt';assert sha(manifest)=='d5790f6ccf79a9ac9a157de62cf89f38c9bc7805ee6da994ef7ed455f252efca'
count=0
for line in manifest.read_text('utf-8-sig').splitlines():
    if not line.strip():continue
    m=re.fullmatch(r'([\da-fA-F]{64})\s+\*?(.+)',line);assert m
    p=(package/m[2]).resolve();assert p.is_relative_to(package.resolve()) and sha(p)==m[1].lower();count+=1
write(OUT/'frozen-final.json',dict(passed=True,package=str(package),manifestSHA=sha(manifest),verifiedEntries=count))
runtime=read(LAB/'Automation/Evidence/runtime-candidate.json')
build=LAB/runtime['buildStatus'];assert read(build)['exitCode']==0 and read(build)['state']=='completed'
module=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
assert sha(module)==runtime['dllHash'].lower()
client=LAB/'Automation/Evidence/client-integration-verification.json';r=read(client)
assert r['passed'] and not r['personalSaveAccessed'] and not r['mapModified']
shutil.copy2(client,OUT/'editor-client-verification.json')
cleanup=read(OUT/'cleanup-review.json')
assert cleanup['completed'] and not cleanup['personalSaveAccessed']
editor=dict(task='MAIN384',installed=True,module=record(module),editorBuild=str(build),backup=runtime['backup'],
    checks=dict(VerifyClient=record(OUT/'editor-client-verification.json')),desktopVerified=True,
    desktopReceipt=record(OUT/'desktop-installation.json'),shippingExeSHA256=digest,
    screenReview=record(OUT/'normal/visual-review.json'),cleanup=cleanup,personalSaveAccessed=False,
    scope='普通编辑器模块以NullRHI验证；画面来自同源普通Shipping独立档，不称人工Play。')
write(OUT/'installed-final.json',editor)
receipt=dict(task='MAIN384',accepted=True,productionSourceIntegrated=True,cpuVerified=True,
    ordinaryClientBuilt=True,ordinaryClientSHA=digest,unrealIntegrated=True,gpuVerified=True,
    desktopInstalled=True,desktopVersion=384,editorBinaryVersion=384,authorRepairs=[],
    frozenPackagesModified=False,personalSaveAccessed=False,unityModified=False,
    native=cpu['verification'],screenshots=record(OUT/'originals-for-claude.json'),
    editor=record(OUT/'installed-final.json'),scope='Only cpart_00470–00475, one private retained MID per cargo actor; Tint/Broad only.',
    failedAttempts=[dict(path=str(OUT/'native-client/151327-884186/native.json'),reason='Wrong synthetic trade_S1 fixture corrected to supplies_S1 contract cargo.'),
                    dict(path=str(OUT/'normal/cook-152717.log'),reason='C4456 in audit include fixed by renaming two local variables; native verification rerun.'),
                    dict(path=str(OUT/'queue101-first-attempt.json'),reason='Capture runner rejected missing explicit MAIN384 path registration before launching. Added only MAIN384 normal root/phase 110; source and safety checks retained.')],
    rollback=dict(source=str(OUT/'backup'),editor=runtime['backup'],desktop=str(OUT/'normal/installed.json')),
    nextAuthorContract='Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json',distribution='MAIN300 unchanged')
write(OUT/'review.json',receipt)
write(LAB/'Docs/ArtContracts/ART-OPT-01-cargo-straps-main384-integration-review.json',receipt)
closeout=f'''**MAIN384 完成回执**：六段固定绑带已正式接入并更新桌面/编辑器至MAIN384。仅cpart_00470–00475使用一个GC持有的私有MID，继承原MI_cmat_0004，只改线性Tint(0.60,0.42,0.14)和Broad0.12；其它126种共享材质使用者、货签、箱壳、护边、灯光、碰撞与存档格式不变。箱壳两次无收益按约停止，作者无返修或重包。

CPU原生完成松开/固定、8箱真实装卸、MID共享和GC、清空回收；原会话与共享材质保持。普通Shipping SHA `{digest}` 的两档F12与窗柱共12张、两档航行定向6张已审阅，完整货运/维修/跨进程恢复通过。原图和SHA见Review384/originals-for-claude.json；属于实际普通客户端玩家视口、独立合成档和脚本机位，不冒称人工游玩或所有货类辨认测试。

首轮合成夹具误用了trade_S1，改为supplies_S1委托箱后通过；首轮封包C4456局部变量重名已修并重测，失败证据保留。桌面原快捷方式和存档参数保持，普通编辑器模块通过VerifyClient、地图不改；分发ZIP仍MAIN300。作者candidate-p0收尾逐文件SHA保持。清理见Review384/cleanup-review.json，保留原图、必要回退及失败证据；自有测试均退出，无原生窗口、输入、UAC和个人档访问。

'''
for path in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
    text=path.read_text('utf-8-sig');start=text.index('## MAIN384');end=text.index('## MAIN383',start)
    assert '**MAIN384 完成回执**' not in text[start:end]
    at=text.index('**给Claude**',start,end);path.write_text(text[:at]+closeout+text[at:],'utf-8')
path=LAB/'Docs/美术资源与优化清单.md';text=path.read_text('utf-8-sig')
text=text.replace('货箱主项停止；绑带隔离通过、未安装','货箱主项停止；六绑带已接入并更新桌面MAIN384')
text=text.replace('六绑带可由工程定向接入，作者原包冻结，无返修或重包','六绑带MAIN384普通客户端及编辑器已接入，作者原包冻结，无返修或重包')
path.write_text(text,'utf-8')
(OUT/'claude-prompt.txt').write_text('先读MAIN384与《玩家界面文案必读》，继续ART-UI-12-patrol-practice-main383.json完整阶段。当前无作者返修：六段绑带已正式接入，原图与SHA见Review384/originals-for-claude.json，冻结包不重渲不重包。主任务完成紧凑演练HUD和当下动作，保留状态、左右推进、航速，不遮接应灯；重复规则移除，重试/其它演练/返回移至暂停或结果页。交720p/1080p可点样板、6–8组关键状态、Slate参数及现有命令映射。独立备用为同演练暂停及接应成功/错过结果页，合并一次交付。不新增玩法、奖励、键位，不挪灯，不做长片；缺字段列出来再转备用。N374-01仍随下次实际UI-11合并。\n','utf-8')
print(json.dumps(dict(task='MAIN384',desktop=384,editor=384,authorRepairs=0)))

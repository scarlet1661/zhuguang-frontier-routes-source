"""Close only after actual visual review, ordinary installation and editor checks."""
import hashlib,json,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior';OUT=LAB/'Automation/Evidence/Review386'
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def ref(p):return dict(path=str(p),sha256=sha(p))
installed=read(OUT/'normal/installed.json');desktop=read(OUT/'desktop-installation.json');cpu=read(OUT/'cpu.json')
assert installed['installed'] and installed['version']==386 and desktop['version']==386 and cpu['passed']
digest=desktop['executableSha256'];assert sha(Path(desktop['executable']))==digest
assert read(OUT/'normal/static.json')['sourceHashes']==cpu['sourceHashes']
for n in ('flow','flight720','flight1080'):
 r=read(OUT/f'normal/{n}.json');assert r['passed'] and r['pid'] is None and r['sha256']==digest
for n in ('visual-review','flight-visual-review'):
 r=read(OUT/f'normal/{n}.json');assert r['passed'] and r['sha256']==digest and r['images']
 assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
for h in (720,1080):
 p=read(OUT/f'terminal/shipping/{h}/phase-111.json')['presentationMetrics']
 assert p['passed'] and p['normalSessionUnchanged'] and p['pulsePassed']
runtime=read(LAB/'Automation/Evidence/runtime-candidate.json');build=LAB/runtime['buildStatus'];r=read(build)
assert r['exitCode']==0 and r['state']=='completed'
module=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert sha(module)==runtime['dllHash'].lower()
client=LAB/'Automation/Evidence/client-integration-verification.json';r=read(client)
assert r['passed'] and not r['personalSaveAccessed'] and not r['mapModified']
shutil.copy2(client,OUT/'editor-client-verification.json')
cleanup=read(OUT/'cleanup-review.json');assert cleanup['completed'] and not cleanup['personalSaveAccessed']
write(OUT/'installed-final.json',dict(task='MAIN386',installed=True,module=ref(module),editorBuild=str(build),backup=runtime['backup'],
 checks=dict(VerifyClient=ref(OUT/'editor-client-verification.json')),desktopVerified=True,desktopReceipt=ref(OUT/'desktop-installation.json'),
 shippingExeSHA256=digest,screenReview=ref(OUT/'normal/visual-review.json'),cleanup=cleanup,personalSaveAccessed=False))
receipt=dict(task='MAIN386',accepted=True,cpuVerified=True,gpuVerified=True,unrealIntegrated=True,desktopInstalled=True,
 ordinaryClientSHA=digest,desktopVersion=386,editorBinaryVersion=386,authorRepairs=[],frozenPackagesModified=False,
 personalSaveAccessed=False,unityModified=False,scope='Twin-drive patrol exercise only: existing Flight237 meshes, white left/right/top, synchronized 1.2s pulse, result override, 6–14px far cards.',
 native=cpu['verification'],screenshots=ref(OUT/'originals-for-claude.json'),editor=ref(OUT/'installed-final.json'),
 limitations=['演练大HUD遮挡仍待Claude UI-12组合验收，本次只完成三灯表现接入。',
 '普通Shipping独立档；主要路径脚本推进，另有正常帧时间闪烁采样；不是人工连续驾驶手感验收。',
 '错过降亮由CPU原生材质检查通过，未额外拍完整错过航迹。'],
 rollback=dict(source=str(OUT/'backup'),editor=runtime['backup'],desktop=str(OUT/'normal/installed.json')),distribution='MAIN300 unchanged')
write(OUT/'review.json',receipt);write(LAB/'Docs/ArtContracts/patrol-main386-integration-review.json',receipt)
text=f'''**MAIN386 完成回执**：巡逻接应三灯已接入并更新桌面/编辑器至MAIN386。仅双推进接应演练使用左右/顶三盏白灯，按演练时钟同步长亮短灭；暂停冻结、进入常亮6、错过常亮1，远景卡6–14px。复用Flight237网格和材质，最多增加三个隐藏备用LOD组件，不新增贴图、碰撞或玩法字段；普通港口双色航标保持。

原生18组位置/时刻、暂停、结果与退出恢复通过，既有HUD/仪表/浮标稳定性通过。同源普通Shipping `{digest}` 两档各9张原图已审阅，另用实际帧时间采样同步亮灭；正常航行两档及完整货运/维修/跨进程恢复通过。原图/SHA见Review386/originals-for-claude.json。旧大HUD仍有遮挡，UI-12尚未安装，不能称完整接应界面完成。

普通编辑器模块通过VerifyClient；桌面快捷方式和原存档参数保持，分发ZIP仍MAIN300。作者包55条哈希复核未变，个人档/Unity/冻结资源未动。清理见Review386/cleanup-review.json，保留失败记录、回退和原图；所有自有测试已结束，本轮验收未检测到原生窗口/OS输入/端点/UAC。MAIN385首轮未归因consent历史保持，不由本次成功倒推来源。

'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
 t=p.read_text('utf8');a=t.index('## MAIN386');b=t.index('## MAIN385',a);assert '**MAIN386 完成回执**' not in t[a:b]
 i=t.index('**给Claude**',a,b)
 t=t[:i]+text+t[i:]
 b=t.index('## MAIN385',a);i=t.index('**给Claude**',a,b)
 next_prompt='**给Claude（更新）**：已发现UI-12 staging-p0正式候选（SHA256SUMS 26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462），本轮仅登记，资源/Slate组合验收接续进行，不能写为已安装。原包冻结，暂停/结果页已交，不再重复派制作。新阶段见 `Docs/ArtContracts/ART-UI-12-patrol-motion-main386.json`：另目录完成紧凑HUD低开销、可中断动效；备用为减少动态与输入可达性终态核对。先用Review386原图/SHA核三灯遮挡，已完成交互不重做，无需重渲长片。出现确切阻断再最小修复，N374-01仍随下一次实际UI-11合并。\n\n'
 p.write_text(t[:i]+next_prompt+t[b:],'utf8')
p=LAB/'Docs/美术资源与优化清单.md';t=p.read_text('utf8')
t=t.replace('MAIN383三灯远距子项通过；MAIN385追尾相机已安装，普通客户端两档18张审阅，接应方向在前方；进入后左灯仍被旧HUD挡，三灯候选尚未正式接入',
 'MAIN385追尾相机与MAIN386三灯已安装；普通客户端两档及正常时间亮灭通过，进入后旧HUD遮挡仍待UI-12')
t=t.replace('新背景与SHA引用Review385/originals-for-claude.json','新背景与SHA引用Review386/originals-for-claude.json').replace('相机已发布MAIN385；HUD与接应灯组合待验','相机/三灯已发布MAIN386；紧凑HUD组合待验')
t+='\n## MAIN386 作者续作\n\nUI-12 staging-p0已交（26c531fa…），包括紧凑HUD和暂停/结果页，工程资源验收待做，原包冻结；不再重复派已有页面。接续阶段见 [局部动效契约](ArtContracts/ART-UI-12-patrol-motion-main386.json)：先用Review386三灯原图核遮挡，然后在另目录完成可中断的小范围动效，备用减少动态/输入可达性终态核对。复用UI-07原则与现有状态；不挪按钮、不假造进度、不重渲长片，与必要小修一次合并。\n'
p.write_text(t,'utf8')
prompt='先读MAIN386、《玩家界面文案必读》和Docs/ArtContracts/ART-UI-12-patrol-motion-main386.json。UI-12 staging-p0（26c531fa…）已登记待工程验收，保持冻结；暂停/结果页已交，不重复制作。先按Review386/originals-for-claude.json原图及SHA核对三灯遮挡，只有确切问题才列最小修复。接着另目录完成紧凑HUD动效阶段：状态立即更新、按钮位置与点击范围不动，局部过渡120–180ms，可中断、不锁输入，暂停冻结、重建不补播；复用UI-07动效原则，不带入交易事件。备用做减少动态与输入可达性终态核对。交一个可点增量、Slate参数表、最多两段3–6秒浏览器短样和两档关键终态；合并一次交付，不重渲、不反复跑无关历史组合，不改玩法、灯位、冻结包或工程。N374-01仍留到下一次实际UI-11交付。\n'
(OUT/'claude-prompt.txt').write_text(prompt,'utf8')
print(json.dumps(dict(task='MAIN386',desktop=386,editor=386,sha=digest)))

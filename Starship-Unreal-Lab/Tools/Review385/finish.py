"""Close MAIN385 after the ordinary binary, editor module and desktop have passed."""
import hashlib,json,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior'
OUT=LAB/'Automation/Evidence/Review385'
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def ref(p):return dict(path=str(p),sha256=sha(p))
installed=read(OUT/'normal/installed.json');desktop=read(OUT/'desktop-installation.json')
assert installed['installed'] and installed['version']==385 and desktop['version']==385
digest=desktop['executableSha256'];assert sha(Path(desktop['executable']))==digest
cpu=read(OUT/'cpu.json');assert cpu['passed']
assert read(OUT/'normal/static.json')['sourceHashes']==cpu['sourceHashes']
for name in ('flow','flight720','flight1080'):
 r=read(OUT/f'normal/{name}.json');assert r['passed'] and r['pid'] is None and r['sha256']==digest
for name in ('visual-review','flight-visual-review'):
 r=read(OUT/f'normal/{name}.json');assert r['passed'] and r['sha256']==digest
 assert r['images'] and all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
for h in (720,1080):
 r=read(OUT/f'terminal-r2/shipping/{h}/phase-111.json')
 assert r['passed'] and r['presentationMetrics']['normalSessionUnchanged']
runtime=read(LAB/'Automation/Evidence/runtime-candidate.json');build=LAB/runtime['buildStatus']
assert read(build)['exitCode']==0 and read(build)['state']=='completed'
module=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
assert sha(module)==runtime['dllHash'].lower()
client=LAB/'Automation/Evidence/client-integration-verification.json';r=read(client)
assert r['passed'] and not r['personalSaveAccessed'] and not r['mapModified']
shutil.copy2(client,OUT/'editor-client-verification.json')
cleanup=read(OUT/'cleanup-review.json');assert cleanup['completed'] and not cleanup['personalSaveAccessed']
attempts=read(OUT/'attempts.json')
attempts['explicitResume']=dict(user='继续',resume=ref(OUT/'resume.json'),
    visual720=ref(OUT/'terminal-r2/shipping/720/status.json'),
    visual1080=ref(OUT/'terminal-r2/shipping/1080/status.json'),
    passed=True,guardsUnchanged=True,originalStoppedAttemptPreserved=True,
    attribution='首轮consent来源仍未确定；本次续验通过不能反推首轮来源。')
attempts['auditTelemetryNote']='phase111在gateFront=false时gateX/gateY不是有效投影，已从验收解释排除；后续改审计时应显式初始化或省略这两个字段。生产相机及有效航行投影不受此诊断字段影响。'
write(OUT/'attempts.json',attempts)
write(OUT/'installed-final.json',dict(task='MAIN385',installed=True,module=ref(module),editorBuild=str(build),
 backup=runtime['backup'],checks=dict(VerifyClient=ref(OUT/'editor-client-verification.json')),
 desktopVerified=True,desktopReceipt=ref(OUT/'desktop-installation.json'),shippingExeSHA256=digest,
 screenReview=ref(OUT/'normal/visual-review.json'),cleanup=cleanup,personalSaveAccessed=False,
 scope='编辑器模块NullRHI验证；画面来自同源普通Shipping独立档，非人工驾驶。'))
receipt=dict(task='MAIN385',accepted=True,cpuVerified=True,ordinaryClientSHA=digest,unrealIntegrated=True,
 gpuVerified=True,desktopInstalled=True,desktopVersion=385,editorBinaryVersion=385,
 authorRepairs=[],frozenPackagesModified=False,personalSaveAccessed=False,unityModified=False,
 scope='Only the patch-practice external camera: ship-local (-4000,0,1100) cm, pitch -9, FOV 64.',
 native=cpu['verification'],screenshots=ref(OUT/'originals-for-claude.json'),editor=ref(OUT/'installed-final.json'),
 limitations=['脚本推进真实演练并从玩家视口截图，未占用用户输入；不是人工连续驾驶手感验收。',
 '本轮不接入UI-12或三灯候选；旧HUD及接应区完整呈现仍待下一轮组合验收。',
 'CPU柜体使用现装维修包资源和同坐标合成锚点；真实柜体由Shipping原图复核。'],
 failureEvidence=ref(OUT/'attempts.json'),rollback=dict(source=str(OUT/'backup'),editor=runtime['backup'],
 desktop=str(OUT/'normal/installed.json')),nextAuthorContract='Docs/ArtContracts/ART-UI-12-patrol-practice-main383.json',
 distribution='MAIN300 unchanged')
write(OUT/'review.json',receipt);write(LAB/'Docs/ArtContracts/practice-camera-main385-review.json',receipt)
close=f'''**MAIN385 完成回执**：推进舱抢修演练的外视已改为沿船头追尾（后40m、上11m、下俯9°、FOV64），桌面与普通编辑器更新至MAIN385。其它演练、正式航行、接应判定、灯和存档格式保持。

原生五方向、暂停、工位/柜体优先与返回、原会话恢复通过；首轮旧宿主缺柜锚点失败保留，补齐合成锚点后通过，真实柜体以Shipping为准。普通客户端 `{digest}` 两档各9张演练原图已逐张审阅，受击、配平派工、授权、近界、进入、切视和退出恢复通过；正常航行两档定向6图及完整货运/维修/跨进程恢复通过。所有实际失败与修正见Review385/attempts.json。

这是相机子项发布，不把UI-12或三灯候选写成已安装；旧HUD遮挡及整体接应表现仍待组合验收。原图与SHA见Review385/originals-for-claude.json，脚本固定状态、真实玩家视口，不称人工驾驶。桌面原快捷方式和存档参数保持，分发ZIP仍MAIN300；个人档/Unity/冻结包未改。自有测试退出；用户明确续验后的terminal-r2及后续回归未检测到原生窗口、键鼠输入或授权事件。首轮未归因consent记录仍保留，不以续验通过倒推其来源；临时缓存清理见cleanup-review.json。

'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
 t=p.read_text('utf-8-sig');a=t.index('## MAIN385');b=t.index('## MAIN384',a)
 assert '**MAIN385 完成回执**' not in t[a:b]
 i=t.index('**给Claude**',a,b);p.write_text(t[:i]+close+t[i:],'utf8')
prompt='先读MAIN385与《玩家界面文案必读》，继续ART-UI-12-patrol-practice-main383.json。当前无模型返修：抢修演练追尾相机已更新，原图及SHA见Review385/originals-for-claude.json；旧斜侧图不再作固定背景，已完成交互无需重做。主任务完成紧凑HUD：状态、左右推进、航速和当下动作，不挡接应区，不缩字硬塞、不重复解释；重试/其它演练/返回收进暂停或结果页。备用完成同演练暂停、接应成功和错过结果页，与主任务合并一次交付720p/1080p可点样板、6–8组关键状态、Slate参数与现有命令映射。不新增玩法、奖励或键位，不挪灯、不重渲长片、不改冻结包；缺接口列出后先做备用。N374-01随下一次实际UI-11合并。\n'
(OUT/'claude-prompt.txt').write_text(prompt,'utf8')
print(json.dumps(dict(task='MAIN385',desktop=385,editor=385,sha=digest)))

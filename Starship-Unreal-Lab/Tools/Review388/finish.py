"""Require completed same-binary acceptance before recording installation."""
import hashlib,json,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior';OUT=LAB/'Automation/Evidence/Review388'
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
installed=read(OUT/'normal/installed.json');desktop=read(OUT/'desktop-installation.json');cpu=read(OUT/'cpu.json')
assert installed['installed'] and installed['version']==388 and desktop['version']==388 and cpu['passed']
digest=desktop['executableSha256'];assert sha(Path(desktop['executable']))==digest
assert read(OUT/'normal/static.json')['sourceHashes']==cpu['sourceHashes']
for n in ('flow','flight720','flight1080'):
 r=read(OUT/f'normal/{n}.json');assert r['passed'] and r['pid'] is None and r['sha256']==digest
for n in ('visual-review','flight-visual-review'):
 r=read(OUT/f'normal/{n}.json');assert r['passed'] and r['sha256']==digest
 assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
for h in (720,1080):
 for phase,count in ((112,18),(113,14)):
  m=read(OUT/f'terminal/shipping/{h}/phase-{phase}.json')['presentationMetrics']
  assert m['passed'] and m['inputPassed'] and m['normalSessionUnchanged'] and len(m['samples'])==count
runtime=read(LAB/'Automation/Evidence/runtime-candidate.json');build=LAB/runtime['buildStatus'];r=read(build)
assert r['exitCode']==0 and r['state']=='completed'
module=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert sha(module)==runtime['dllHash'].lower()
source=LAB/'Plugins/WayfarerRuntime/Source';host=Path(r['package'])/'Plugins/WayfarerRuntime/Source'
assert all(sha(source/k)==v and sha(host/k)==v for k,v in cpu['sourceHashes'].items())
client=LAB/'Automation/Evidence/client-integration-verification.json';r=read(client)
assert r['passed'] and not r['personalSaveAccessed'] and not r['mapModified'];shutil.copy2(client,OUT/'editor-client-verification.json')
cleanup=read(OUT/'cleanup-review.json');assert cleanup['completed'] and not cleanup['personalSaveAccessed']
pkg=ART/'artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-motion';package=read(OUT/'package.json')
assert sha(pkg/'SHA256SUMS.txt')==package['manifestSHA'] and all(sha(pkg/k)==v for k,v in package['files'].items())
write(OUT/'installed-final.json',dict(task='MAIN388',installed=True,module=ref(module),editorBuild=str(build),backup=runtime['backup'],checks=dict(VerifyClient=ref(OUT/'editor-client-verification.json')),desktopReceipt=ref(OUT/'desktop-installation.json'),shippingExeSHA256=digest,cleanup=cleanup,personalSaveAccessed=False))
receipt=dict(task='MAIN388',resourceReview='accepted and integrated',package=ref(pkg/'SHA256SUMS.txt'),installed=True,unrealVerified=True,gpuVerified=True,desktopVersion=388,editorVersion=388,ordinaryClientSHA=digest,authorBlockingRepairs=[],screenshotIndex=ref(OUT/'originals-for-claude.json'),installation=ref(OUT/'installed-final.json'),limits=read(OUT/'normal/visual-review.json')['scope'],personalSaveAccessed=False,unityModified=False,evidence=dict(native=ref(OUT/'cpu.json'),browser=ref(OUT/'browser/motion-checks.json'),shipping=ref(OUT/'normal/visual-review.json')),distribution='Existing archive unchanged')
write(LAB/'Docs/ArtContracts/ART-UI-12-patrol-motion-main388-review.json',receipt);write(OUT/'review.json',receipt)
report=f'''**MAIN388 完成回执**：两条局部动效已接入并更新桌面/编辑器至MAIN388。状态底带180ms、当前琥珀动作160ms，独立播放器，只绘制不变换点击区。暂停、切视、结果、重开和尺寸变化清除，恢复不补播；快速同类重入从当前亮度接续；共用减少动态效果开关。命令、键位、玩法、灯位与存档格式不变。

作者42文件工作区哈希和366项只读浏览器检查通过；原生生命周期、时长、绘制属性与旧HUD/仪表/三灯通过。同源普通Shipping `{digest}` 完成两档各14张时序探针与18张实际演练链原图、正常航行两档及跨进程货运/维修；普通编辑器VerifyClient通过。时序探针是标注的合成阶段、实际Slate帧时间/GPU绘制；操作链为脚本驱动客户端，不称人工驾驶。原图/SHA见Review388/originals-for-claude.json。首轮原生回退探针漏走Tick，修正测试后复验通过，失败记录保留；其它尝试按原始回执。

作者包未改、无阻断返修；个人档与Unity未访问，快捷方式和原存档参数保持，分发ZIP未重做。清理见Review388/cleanup-review.json，复用热缓存按既有预算保留，避免下轮无谓全编。

'''
prompt='''先读MAIN388回执、《玩家界面文案必读》和《美术资源与优化清单》。P0与staging-motion保持冻结，不重渲或重包，本轮无作者阻断。主要阶段：用Review388/originals-for-claude.json同版原图/SHA，收口进入演练、受击、派工、授权、接手/完工、接应结果、重开及返回开始界面的连续核对；只补实际缺失的状态映射，检查旧样板是否仍有重复说明或错误退出路径，不再设计另一套布局。合成时序/受阻探针明确标注，不充作自然游玩。备用：同一路径核对减少动态、暂停恢复和键盘终态，仅交可复现问题与最小建议，合并一次交付；无问题交简短收口记录，不新增原图副本。不为保持忙碌猜接口、扩展模型或渲染长片。N374-01仍留下一次实际UI-11交付。'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
 t=p.read_text('utf8');a=t.index('## MAIN388');b=t.index('## MAIN387',a);i=t.index('**给Claude',a,b);p.write_text(t[:i]+report+'**给Claude（更新）**：'+prompt+'\n\n'+t[b:],'utf8')
p=LAB/'Docs/美术资源与优化清单.md';t=p.read_text('utf8');t+='\n## MAIN388 演练局部动效\n\nP0与staging-motion保持冻结，独立播放器已通过普通Shipping两档时序与操作链验收，更新桌面/编辑器。无作者阻断，不重复制作此阶段；原图Review388/originals-for-claude.json。只收口同版连续路径、减少动态和焦点检查，有实际问题再最小增量。\n';p.write_text(t,'utf8')
(OUT/'claude-prompt.txt').write_text(prompt+'\n','utf8')
print(json.dumps(dict(task='MAIN388',desktop=388,editor=388,sha=digest)))

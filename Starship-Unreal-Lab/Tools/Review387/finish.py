"""Finalize MAIN387 only with same-client visual, runtime, installation and cleanup evidence."""
import hashlib,json,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ART=LAB.parent/'Starship-Interior';OUT=LAB/'Automation/Evidence/Review387'
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
installed=read(OUT/'normal/installed.json');desktop=read(OUT/'desktop-installation.json');cpu=read(OUT/'cpu.json')
assert installed['installed'] and installed['version']==387 and desktop['version']==387 and cpu['passed']
digest=desktop['executableSha256'];assert sha(Path(desktop['executable']))==digest
assert read(OUT/'normal/static.json')['sourceHashes']==cpu['sourceHashes']
for n in ('flow','flight720','flight1080'):
 r=read(OUT/f'normal/{n}.json');assert r['passed'] and r['pid'] is None and r['sha256']==digest
for n in ('visual-review','flight-visual-review'):
 r=read(OUT/f'normal/{n}.json');assert r['passed'] and r['sha256']==digest and r['images']
 assert all(sha(Path(x['path']))==x['sha256'] for x in r['images'])
for h in (720,1080):
 m=read(OUT/f'terminal/shipping/{h}/phase-112.json')['presentationMetrics']
 assert m['passed'] and m['inputPassed'] and m['normalSessionUnchanged'] and len(m['samples'])==18
runtime=read(LAB/'Automation/Evidence/runtime-candidate.json');build=LAB/runtime['buildStatus'];r=read(build)
assert r['exitCode']==0 and r['state']=='completed'
module=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert sha(module)==runtime['dllHash'].lower()
source=LAB/'Plugins/WayfarerRuntime/Source'
assert all(sha(source/k)==v for k,v in cpu['sourceHashes'].items())
host=Path(r['package'])/'Plugins/WayfarerRuntime/Source';assert all(sha(host/k)==v for k,v in cpu['sourceHashes'].items())
client=LAB/'Automation/Evidence/client-integration-verification.json';r=read(client)
assert r['passed'] and not r['personalSaveAccessed'] and not r['mapModified']
shutil.copy2(client,OUT/'editor-client-verification.json')
cleanup=read(OUT/'cleanup-review.json');assert cleanup['completed'] and not cleanup['personalSaveAccessed']
pkg=ART/'artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-p0'
assert sha(pkg/'SHA256SUMS.txt')=='26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462'
for row in read(OUT/'package.json')['files']:assert sha(pkg/row['path'].lstrip('* '))==row['sha256']
write(OUT/'installed-final.json',dict(task='MAIN387',installed=True,module=ref(module),editorBuild=str(build),backup=runtime['backup'],
 checks=dict(VerifyClient=ref(OUT/'editor-client-verification.json')),desktopReceipt=ref(OUT/'desktop-installation.json'),
 shippingExeSHA256=digest,screenReview=ref(OUT/'normal/visual-review.json'),cleanup=cleanup,personalSaveAccessed=False))
p=LAB/'Docs/ArtContracts/ART-UI-12-patrol-practice-main387-review.json';receipt=read(p)
receipt.update(resourceReview='accepted and integrated',installed=True,unrealVerified=True,gpuVerified=True,
 desktopVersion=387,editorVersion=387,ordinaryClientSHA=digest,authorBlockingRepairs=[],
 screenshotIndex=ref(OUT/'originals-for-claude.json'),installation=ref(OUT/'installed-final.json'),
 limits=read(OUT/'normal/visual-review.json')['scope'],personalSaveAccessed=False,unityModified=False,distribution='MAIN300 archive unchanged')
receipt['evidence'].update(native=ref(OUT/'cpu.json'),shipping7201080=ref(OUT/'normal/visual-review.json'))
receipt['nextAuthorTask']='Use Review387 same-version originals by path/SHA. Continue the existing MAIN386 motion contract, not another static HUD rebuild; combine only demonstrated blocking fixes.'
write(p,receipt);write(OUT/'review.json',receipt)
report=f'''**MAIN387 完成回执**：ART-UI-12 P0已接入抢修演练，编辑器和桌面更新为MAIN387。采用“接应区”及command-map六处状态文案；固定空槽、四列动作、同位暂停/结果出口，复用BenchButton并回焦游戏视口。受阻按P.Elapsed连续0.5s进入结构键；航速/时钟只刷新读数，不反复建控件。原12命令及守卫、正式玩法和存档格式保持。

作者67文件哈希及只读浏览器检查通过；原生空槽、缺件/暂停守卫、结构稳定、时钟去抖、旧相机/三灯/仪表通过。普通Shipping `{digest}` 两档各18张实际玩家视口逐屏审阅，实际Slate双击配平不误触恢复全推，Esc忽略连发、失焦暂停、一次领件，修复后进入与未配平错过接应区均验证。演练退出后独立档内存/磁盘一致。另通过同源正常航行两档及跨进程货运/维修，普通编辑器VerifyClient通过。

原图与SHA见Review387/originals-for-claude.json。受阻画面为明确标注的合成路径探针；本轮为脚本驱动实际客户端，不称人工全程驾驶，航行回归使用加速模拟定向截图。静态P0已安装，动效仍待作者下一阶段。首次编译因验收脚本调用私有接口失败，已改为引擎失焦广播；首次720p流程又暴露脚本派工过晚、抢修未完已进入接应区，修正为受击后及时派工后两档均通过。两次失败证据保留，玩法时长未改，不是作者返修。桌面快捷方式/存档参数保持，分发ZIP仍MAIN300；个人档/Unity/冻结包未动，清理见Review387/cleanup-review.json。

'''
prompt='''先读MAIN387回执、《玩家界面文案必读》和ART-UI-12-patrol-motion-main386.json。P0已安装、两档实际客户端验收通过，暂无作者阻断返修；staging-p0保持冻结。按Review387/originals-for-claude.json的路径与SHA换用同版底图，保留合成受阻探针标记，不重画、不改原图数字。随后继续已约定的主要动效阶段：只对状态切换、动作可用和进入/错过结果做120–180ms局部过渡，状态即时生效，按钮及点击区固定，可中断、不锁输入；暂停冻结，重建不补播，不新增倒计时或进度。交可点增量、Slate参数表和两档关键终态，最多两段3–6秒浏览器短样，不渲染长片。备用项：减少动态与键盘/焦点终态检查，复用同一组状态，和确有必要的小修合并交付。不要重复P0控制布局，不改玩法、灯位、冻结包、工程或存档；N374-01仍随下一次实际UI-11合并。'''
for p in (LAB/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
 t=p.read_text('utf8');a=t.index('## MAIN387');b=t.index('## MAIN386',a);assert '**MAIN387 完成回执**' not in t[a:b]
 i=t.index('**给Claude**',a,b);t=t[:i]+report+'**给Claude（更新）**：'+prompt+'\n\n'+t[b:];p.write_text(t,'utf8')
p=LAB/'Docs/美术资源与优化清单.md';t=p.read_text('utf8')
t=t.replace('相机/三灯已发布MAIN386；紧凑HUD组合待验','相机/三灯与紧凑HUD组合已发布MAIN387；动效按MAIN386契约续作')
t=t.replace('工程资源验收待做，原包冻结','MAIN387普通Shipping两档及原生验收通过，已接入编辑器和桌面，原包冻结').replace('先用Review386三灯原图核遮挡','先用Review387/originals-for-claude.json同版原图核遮挡')
t+='\n## MAIN387 紧凑抢修演练 HUD\n\nP0保持冻结，静态界面已安装并通过普通Shipping两档各18帧与操作路径，暂无作者阻断返修。同版底图见Review387/originals-for-claude.json。只继续既定局部动效完整阶段，备用减少动态/键盘焦点终态核对；已有页面与交互不重做。\n';p.write_text(t,'utf8')
(OUT/'claude-prompt.txt').write_text(prompt+'\n','utf8')
print(json.dumps(dict(task='MAIN387',desktop=387,editor=387,sha=digest)))

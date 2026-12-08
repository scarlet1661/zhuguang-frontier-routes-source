"""Retain the unfinished release after an unattributed authorization process; no client launch."""
import hashlib,json,shutil,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review385'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def ref(p):return dict(path=str(p),sha256=sha(p))
sys.path.insert(0,str(LAB/'Tools/Workflow'));import gpu_queue as q
c=q.connect(q.DB);rows=[dict(r) for r in c.execute('select * from jobs where version=385')]
assert {r['id'] for r in rows}=={106,107,108,109,110}
assert all(r['status'] in ('pending','failed') for r in rows)
write(OUT/'queue-before-safety-hold.json',rows)
# Do not let an unrelated drain automatically start the remaining same-build tests.
c.execute("update jobs set status='review' where version=385 and status='pending'");c.commit();c.close()
sec=LAB/'Automation/Evidence/ShippingAcceptance/main385-attribution.json'
shutil.copy2(sec,OUT/'security-attribution.json')
auth=OUT/'terminal/shipping/720/authorization-111.json';status=read(OUT/'terminal/shipping/720/status.json')
assert not status['passed'] and status['pid'] is None and not status['nativeWindows'] and not status['osInput']
picture=OUT/'terminal/shipping/720/practice-depart.png'
digest=read(OUT/'normal/plan.json')['normalExecutableSHA']
write(OUT/'originals-for-claude.json',dict(task='MAIN385',executableSHA=digest,completeVisualAcceptance=False,
 images=[dict(**ref(picture),height=720,state='practice-depart',actualClient=True,inspected=True)],
 observations=['出发帧沿船头追尾，船体位于下部，现装两灯位于前方。','旧左侧演练面板尚未重构。'],
 limits=['仅取得一张720p出发原图；其余过程和1080p未验，不能据此宣布接应或整体画面通过。'],
 author='只按此状态和SHA引用；其它状态继续用明确标注的布局示意，不重做已完成交互。'))
cleanup=LAB/'Automation/Evidence/Cleanup-20261106-162303-054/result.json';clean=read(cleanup)
write(OUT/'cleanup-review.json',dict(completed=clean.get('state')=='completed',result=ref(cleanup),
 scope='Only the two closed fresh BuildRuntime host Intermediate directories; candidate binaries retained.',
 personalSaveAccessed=False))
attempts=read(OUT/'attempts.json')
attempts['attempts'].append(dict(path=str(auth),result='stopped-by-safety-guard',
 cause='consent.exe observed 16:19:10; no game in captured ancestry; visible prompt and caller not established.',
 relatedProcess='smartscreen.exe created 16:19:09; temporal coincidence only, not attribution.',
 userResponse='没有看到授权窗口／不确定',securityEvents=ref(sec),
 noAutomaticRetry=True,noGuardRelaxation=True))
write(OUT/'attempts.json',attempts)
receipt=dict(task='MAIN385',state='visual-acceptance-held',productionSourceIntegrated=True,cpuVerified=True,
 ordinaryClientBuilt=True,ordinaryClientSHA=digest,editorBuilt=True,editorInstalled=False,
 gpuVerified=False,desktopInstalled=False,desktopVersion=384,editorBinaryVersion=384,
 authorRepairs=[],frozenPackagesModified=False,personalSaveAccessed=False,unityModified=False,
 scope='Patch-practice chase camera only; no HUD, lamp, flight-rule or save-format change.',
 cpu=ref(OUT/'cpu.json'),editorBuild=ref(LAB/'Automation/Evidence/BuildRuntime-20261106-161900-955-status.json'),
 partialOriginals=ref(OUT/'originals-for-claude.json'),security=ref(OUT/'security-attribution.json'),
 authorizationSnapshot=ref(auth),attempts=ref(OUT/'attempts.json'),cleanup=ref(OUT/'cleanup-review.json'),
 remaining=['Resolve the authorization observation before any explicit guarded retry; do not auto-retry.',
 'Retain first incomplete 720p attempt in a separate evidence directory before retrying.',
 'Complete same-SHA phase111 both resolutions, flight both resolutions and cross-process freight.',
 'Review all original images; only then install ordinary module/client and verify desktop routing.'],
 queue=dict(failed=106,review=[107,108,109,110]),distribution='MAIN300 unchanged',selfOwnedProcessesRunning=False)
write(OUT/'review.json',receipt);write(LAB/'Docs/ArtContracts/practice-camera-main385-review.json',receipt)
text='''**MAIN385 待实拍续验**：普通Shipping `2ba44b08b8df474cb875541c17b50f414273bcd7fd416f7c9cb65cc4a2066ca9` 和普通编辑器模块已编译。队列106首次720p运行只取得practice-depart原图，16:19:10安全门禁发现consent.exe并停止自有客户端；未见游戏祖先，不能归因于候选，也不能确认实际弹窗。用户回答“没有看到授权窗口／不确定”。同期smartscreen.exe启动只记时间关联；两个可读安全通道无本候选路径防火墙事件、UAC新增0，不把无事件写成已排除风险。没有绕过门禁、点击提示或自动重试，107–110置review防止其它drain续跑。

CPU与编译通过不等于画面/发布通过：桌面及编辑器仍MAIN384，新候选未安装。仅一张720p出发原图可引用，索引Review385/originals-for-claude.json；其余两档演练全程、正式航行、货运跨进程和安装待验。当前无自有测试常驻。已按计划清理结束编译宿主两处Intermediate约2.796GiB，保留候选、回退、失败记录及原图；个人档、Unity、冻结包不动。安全证据与后续恢复条件见Review385/review.json。

'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
 t=p.read_text('utf-8-sig');a=t.index('## MAIN385');b=t.index('## MAIN384',a)
 assert '**MAIN385 待实拍续验**' not in t[a:b]
 i=t.index('**给Claude**',a,b);p.write_text(t[:i]+text+t[i:],'utf8')
prompt='先读MAIN385和《玩家界面文案必读》，继续ART-UI-12-patrol-practice-main383.json。无模型返修，不重渲绑带/窗柱/货签/灯。主任务完成推进抢修演练紧凑HUD：状态、左右推进、航速和当下动作；重试、其它演练、返回放暂停或结果页，不挡接应区、不缩字硬塞、不重复规则。备用完成同演练暂停、接应成功/错过结果页，仅复用现有命令，与主任务合并一次交付两档可点样板、6–8组状态、Slate参数与命令映射。工程已做沿船头追尾，但画面验收因未归因的系统授权进程暂缓，桌面仍384；Review385/originals-for-claude.json只有一张720p出发原图，可按SHA用于该状态，不能标全程或1080p通过。其余状态先用清楚标注的布局示意，不等GPU、不重做交互、不做长片；冻结包不改。N374-01随下一实际UI-11交付合并。\n'
(OUT/'claude-prompt.txt').write_text(prompt,'utf8')
print(json.dumps(dict(task='MAIN385',state=receipt['state'],desktop=384,editor=384)))

"""Reuse the fixed ordinary-client release path with MAIN390-only phase allowlists."""
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;O=H.parent/'Review389'
names=['title-cancel-practice','light-start','shield-start','shield-other','shield-ready','shield-paused','shield-result','title-after-shield','title-cancel-quit','light-keyboard','limp-start','limp-other','limp-ready','limp-paused','limp-result','title-after-limp','title-motion','light-return-ready','light-paused','title-after-light','title-cancel-credits','title-credits','title-final']
t=(O/'publish.py').read_text('utf8').replace('389','390')
a=t.index('    113:');b=t.index('\n    112:',a);t=t[:a]+'    114: '+repr(names)+','+t[b:]
t=t.replace('Review387/normal/installed.json','Review389/normal/installed.json').replace('client.install(387,390)','client.install(389,390)')
(H/'publish.py').write_text(t,'utf8')
t=(O/'queue.py').read_text('utf8').replace('389','390').replace('focus390','input390').replace("focusCheck='phase112 hud-balanced: press fullthrust, move out, release; Enter/Space cannot execute; Space must reach PlayerController; copied manual physics verifies ascent mapping'", "focusCheck='phase114 title cancel/keyboard, legacy-pane double click and paused/result controls; phase112 existing patch cancellation/Space regression'")
(H/'queue.py').write_text(t,'utf8')
for name in ('desktop.ps1','record_editor.py'):
 t=(O/name).read_text('utf8').replace('389','390').replace('Review387/desktop-installation.json','Review389/desktop-installation.json')
 (H/name).write_text(t,'utf8')
t=(O/'cleanup.ps1').read_text('utf8').replace('389','390').replace('388','389').replace('desktop387 rollback','desktop389 rollback')
(H/'cleanup.ps1').write_text(t,'utf8')
p=L/'Tools/Session370/capture.py';t=p.read_text('utf8')
key="            (LAB/'Automation/Evidence/Review389/normal').resolve(): (389, 'Review389'),"
assert key in t and 'Review390/normal' not in t
t=t.replace(key,key+"\n            (LAB/'Automation/Evidence/Review390/normal').resolve(): (390, 'Review390'),")
t=t.replace('SHOTS.keys()==({112,113}', 'SHOTS.keys()==({112,114} if normal_version==390 else {112,113}')
t=t.replace('version in (388,389) and phase==112 and 113 in SHOTS','version in (388,389,390) and phase==112 and (113 in SHOTS or 114 in SHOTS)')
p.write_text(t,'utf8')
p=L/'Tools/Workflow/gpu_queue.py';t=p.read_text('utf8');assert "'input390'" not in t
t=t.replace('CLIENT_LANES={',"CLIENT_LANES={\n    'input390':(390,EV/'Review390/normal','../Review390/publish.py','terminal',[114,112]),\n    'flight390':(390,EV/'Review390/normal','../Review390/publish.py','flight',[28,29]),\n    'freight390':(390,EV/'Review390/normal','../Review390/publish.py','flow',[0,1,2,3]),")
p.write_text(t,'utf8')
t=(O/'review.py').read_text('utf8').replace('Review389','Review390').replace("task='MAIN389'","task='MAIN390'")
a=t.index("  mp=read(root/'phase-113.json')");b=t.index('\n else:',a)
t=t[:a]+'''  mp=read(root/'phase-114.json')['presentationMetrics'];assert mp['passed'] and mp['inputPassed'] and mp['normalSessionUnchanged']
  names+=tuple(n+'.png' for n in publish.SHOTS[114])
  assert len(mp['samples'])==23 and all(x.get('passed',x.get('stateUnchanged',False)) for x in mp['checks'])
  layout.append(dict(height=h,titleCancelOutlineMatchesFocus=True,doubleClickNoFallthrough=True,resultSurvivesPause=True,disabledInactiveActions=True))'''+t[b:]
a=t.index(" observations=['两档普通客户端");b=t.index(" write(OUT/'originals-for-claude.json'",a)
t=t[:a]+''' observations=['两档开始界面取消点击后描边与焦点一致，Enter/空格执行可见选中项；退出项仅取消点击与移出，不实际退出测试。',
  '轻载、艉盾、带伤脱离的切换、暂停和返回双击不再触发重建后控件；减少动态只切换一次。',
  '艉盾/带伤脱离结束后Esc或失焦保留结果，暂停与结果中的姿态/推力动作禁用。',
  '抢修演练原18帧链、取消点击Enter/空格与控制器上升映射回归通过。']
 limits=['普通Shipping独立档，由客户端内部Slate事件脚本操作，不使用系统鼠标键盘，不称人工连续游玩。',
  '结果状态通过真实模拟推进到结束；phase112受阻为已标注的合成探针，不声称全路线人工手感。']
'''+t[b:]
(H/'review.py').write_text(t,'utf8')
print('MAIN390 fixed release tools ready')
